# МАА-н Удирдлагын Систем — Техникийн Баримт Бичиг

**Технологи:** Django 6.0.1 · Python 3.14 · PostgreSQL · Tailwind CSS · Chart.js  
**Үндсэн апп:** `cow/` · Тохиргоо: `farmfront/`

---

## 1. Өгөгдлийн Сангийн Загвар (Models)

### 1.1 Хэрэглэгч — `Users`
**Хүснэгт:** `cow_users`  
Django-н стандарт `AbstractUser`-аас удамшуулсан. Нэмэлт талбарууд:

| Талбар | Төрөл | Утга |
|--------|-------|------|
| `role` | CharField | AD/MA/MAT/MZ/ME/TB |
| `gender` | CharField | M/F |
| `birth_date` | DateField | Төрсөн огноо |
| `phone` | CharField | Утасны дугаар |

**Эрхийн систем:**  
`role` талбарын утгаар `@role_required(...)` decorator хандалтыг хязгаарлана.
- `AD` (Админ) — бүх хуудас
- `MZ` (Мал зүйч) — тайлан, жагсаалт, хуанли
- `ME` (Малын эмч) — эмнэлгийн бүртгэл, vet visit
- `MA` (Малчин) — дашбоард
- `TB` (Тоо бүртгэгч) — хязгаарлагдмал

`has_perm()` override: Малын эмч Django admin-д зөвхөн `VET_ALLOWED_MODELS`-д бүртгэгдсэн загваруудыг (`vaccine`, `parasite`, `healthrecord`, `diagnosis`, `livestockexit`, `otheranimal`) удирдах боломжтой.

---

### 1.2 Суурь — `Herd`
**Хүснэгт:** `cow_herd`

| Талбар | Утга |
|--------|------|
| `name` | Суурийн нэр |
| `location` | Бэлчээр бүс |
| `herders` | M2M → Users (хариуцсан малчид) |

Малчин хэрэглэгч нэвтэрч орход `request.user.herds.all()` гэж **зөвхөн өөрийн суурийн малыг** харна.

---

### 1.3 Суурийн Жирэмсний Өнгө — `HerdPregnancyColor`
**Хүснэгт:** `cow_herdpregnancycolor`

| Талбар | Утга |
|--------|------|
| `herd` | FK → Herd |
| `month_from` | Сараас (≥) |
| `month_to` | Сар хүртэл (<) |
| `color` | Hex өнгө (#RRGGBB) |
| `label` | Нэршил (жишээ: "Эрт жирэмсэн") |

Төллөлтийн хуанлид тухайн суурийн үнээний жирэмсний сар `month_from ≤ X < month_to` мужтай тохирох үед тодорхой өнгөөр харуулна. Нэг суурьт олон дүрэм байж болно, давхцал JS дээр шалгагдана.

---

### 1.4 Үхэр — `Cow`
**Хүснэгт:** `cow_cow`  
Системийн гол загвар.

| Талбар | Утга |
|--------|------|
| `chip` | Электрон чип дугаар |
| `birk` | Бирк дугаар (хавчаар) |
| `gender` | Эр/Эм |
| `state` | `хэвийн` / `хэвийн биш` / `үхсэн` |
| `birth_date` | Төрсөн огноо |
| `herd` | FK → Herd |
| `breed` | FK → Breed |
| `color` | FK → Color |
| `mother` | FK → self (эх үнээ) |
| `sire_group` | FK → SireGroup (байгалийн хээлтүүлэг) |
| `semen_id` | Зохиомол хээлтүүлгийн үрийн код |
| `breeding_method` | NAT/AI |

**Автомат логик (save override):**  
Шинэ тугал бүртгэхэд эхийн хамгийн сүүлийн хээлтүүлгийн мэдээллийг (`insemination_type`) шалгаж:
- Байгалийн → `sire_group` автоматаар орно
- Зохиомол → `semen_id` хадгалагдана

**Property-үүд:**
- `age_display` — "2 нас 3 сар" форматтай нас
- `age_in_months` — Сараар нас (тооцоололд хэрэглэнэ)
- `latest_weight` — Хамгийн сүүлийн жин (`WeightLog.weights.first()`)
- `is_pregnant` — Сүүлийн Эерэг хээлтүүлгээс 285 хоног өнгөрөөгүй эсэх
- `is_currently_sick` — Сүүлийн `HealthRecord` нь sick/treating/quarantine эсэх
- `get_analysis()` — Жингийн дүгнэлт (хас/өсөлт/махлах боломжтой)

**UniqueConstraint:** `chip + birk` хосолсон давхардлыг DB түвшинд хориглоно.

---

### 1.5 Хээлтүүлэг — `Insemination`
**Хүснэгт:** `cow_insemination`

| Талбар | Утга |
|--------|------|
| `cow` | FK → Cow (зөвхөн эм) |
| `insemination_type` | `natural` / `ai` |
| `date` | Хээлтүүлсэн огноо |
| `sire_group` | FK → SireGroup (байгалийн бол) |
| `semen_code` | Үрийн код (зохиомол бол) |
| `result` | `Хүлээгдэж буй` / `Эерэг` / `Сөрөг` |

**Чухал тэмдэглэл:** `result='Эерэг'` гэдэг нь `\u042d\u0435\u0440\u044d\u0433` (е = \u0435, Russian IE) байна. Бусад газарт `\u044d` (Mongolian E) ашиглавал DB шүүлтэд олдохгүй.

**Validation (clean):**
- Байгалийн хээлтүүлэгт `sire_group` заавал
- Зохиомол хээлтүүлэгт `sire_group` байж болохгүй

---

### 1.6 Тугаллалт — `CalvingRecord`
**Хүснэгт:** `cow_calvingrecord`

| Талбар | Утга |
|--------|------|
| `breeding_event` | OneToOne → Insemination (`related_name='calving'`) |
| `mother` | FK → Cow |
| `calving_date` | Төллөсөн огноо |
| `status` | `success` / `miscarriage` |

Хээлтүүлэгт `calving__isnull=True` шүүлт тавьснаар **одоо хээлтэй, төлөөгүй** үнээнүүдийг олно. Төллөлтийн хуанли энд тулгуурлана.

---

### 1.7 Эрүүл Мэндийн Бүртгэл — `HealthRecord`
**Хүснэгт:** `cow_healthrecord`

| Талбар | Утга |
|--------|------|
| `cattle` | FK → Cow (null боломжтой) |
| `other_animal` | FK → OtherAnimal (null боломжтой) |
| `diagnosis` | FK → Diagnosis |
| `status` | `sick` / `treating` / `recovered` / `quarantine` |
| `symptoms` | Шинж тэмдэг |
| `treatment` | Хийгдэж буй эмчилгээ |
| `discovered_date` | Илэрсэн огноо |
| `recovered_date` | Эдгэрсэн огноо |
| `follow_up_date` | Дахин үзлэгийн огноо |

`cattle` эсвэл `other_animal` — нэг нь null байна (хоёул биш).

**post_save сигнал (`handle_cow_status_on_health_record`):**  
HealthRecord хадгалагдах бүрт:
- `recovered` → Cow.state = `хэвийн` (өөр идэвхтэй өвчин байхгүй бол)
- `sick/treating/quarantine` → Cow.state = `хэвийн биш`
- `other_animal` бүртгэл бол Cow.state-д хүрэхгүй (null guard)

---

### 1.8 Вакцины Бүртгэл — `VaccinationRecord`
**Хүснэгт:** `cow_vaccinationrecord`

Вакцин нь өвчлөл биш тул `HealthRecord`-оос тусдаа хүснэгт.  
`cattle` эсвэл `other_animal` (нэг нь null).

| Талбар | Утга |
|--------|------|
| `vaccine` | FK → Vaccine |
| `vaccinated_date` | Вакцин хийсэн огноо |
| `dose` | Тун (жишээ: "5ml") |
| `recorded_by` | FK → Users |

---

### 1.9 Туулга — `ParasiteRecord`
**Хүснэгт:** `cow_parasiterecord`

| Талбар | Утга |
|--------|------|
| `drug_name` | FK → Parasite |
| `treated_date` | Туулга хийсэн огноо |
| `next_due_date` | Дараагийн шаардлагатай огноо |
| `recorded_by` | FK → Users |

---

### 1.10 Малын Хорогдлын Акт — `LivestockExit`
**Хүснэгт:** `cow_livestockexit`

| Талбар | Утга |
|--------|------|
| `cow` | OneToOne → Cow (`related_name='exit_record'`) |
| `exit_type` | `DEATH` / `SLAUGHTER` / `SALE` / `LOST` |
| `date` | Огноо |
| `reason` | Шалтгаан/Онош |
| `approved_by_vet` | FK → Users (малын эмч) |
| `witness_malchin` | FK → Users (малчин) |
| `document_no` | Актны дугаар (unique) |

**save override:** LivestockExit хадгалагдах бүрт `cow.state = 'үхсэн'` автоматаар болно.

---

### 1.11 Нядалгаа/Борлуулалтын Төлөвлөгөө — `SlaughterSalePlan`
**Хүснэгт:** `cow_slaughtersaleplan`

| Талбар | Утга |
|--------|------|
| `cow` | FK → Cow |
| `action_type` | `SLAUGHTER` / `LIVE_SALE` |
| `status` | `planned` → `done` / `cancelled` |
| `scheduled_date` | Товлосон огноо |
| `actual_date` | Хийгдсэн огноо |
| `price` | Үнэ (₮) |
| `created_by` | FK → Users |

---

### 1.12 Жингийн Бүртгэл — `WeightLog`
**Хүснэгт:** `cow_weightlog`

```
Cow ←(1:N)— WeightLog
```

`ordering = ['-date_measured']` — `cow.weights.first()` нь хамгийн сүүлийн жин.  
350кг ≥ болбол `get_analysis()` → "МАХЛАХ БОЛОМЖТОЙ".

---

### 1.13 Идэвхийн Лог — `AuditLog`
**Хүснэгт:** `cow_auditlog`

| Талбар | Утга |
|--------|------|
| `user` | FK → Users |
| `action` | `herd_move/color_change/chip_change/vet_record/exit/slaughter_plan/slaughter_done` |
| `cow` | FK → Cow (null боломжтой, мал устгагдсан ч хэвээр) |
| `cow_repr` | Бирк/чип-ийн текст хуулбар (cow устсан ч харагдана) |
| `details` | Нэмэлт тайлбар |
| `timestamp` | auto_now_add |

`write_log(user, action, cow, details)` хэлбэрээр view-аас дуудагдана.  
Зөвхөн `AD` (Админ) эрхтэй хэрэглэгч `/audit-log/` хуудсыг харна.

---

## 2. Загваруудын Харилцаа (Entity Relationship)

```
Users ←(M2M)→ Herd
Herd ←(1:N)→ Cow
Herd ←(1:N)→ HerdPregnancyColor
Herd ←(1:N)→ OtherAnimal

Cow ←(1:N)→ Insemination
Cow ←(1:N)→ HealthRecord
Cow ←(1:N)→ VaccinationRecord
Cow ←(1:N)→ ParasiteRecord
Cow ←(1:N)→ WeightLog
Cow ←(1:N)→ HerdMovement
Cow ←(1:N)→ SlaughterSalePlan
Cow ←(1:N)→ AuditLog
Cow ←(1:1)→ LivestockExit
Cow ←(FK self)→ Cow (mother)

Insemination ←(1:1)→ CalvingRecord (related_name='calving')

OtherAnimal ←(1:N)→ HealthRecord
OtherAnimal ←(1:N)→ VaccinationRecord
OtherAnimal ←(1:N)→ ParasiteRecord

SireGroup ←(M2M)→ Cow (bulls)
```

---

## 3. URL Маршрут ба View-үүд

| URL | View функц | Эрх | Хийдэг зүйл |
|-----|-----------|-----|-------------|
| `/dashboard/` | `dashboard` | Бүгд | Хэрэглэгчийн суурийн мал, навигаци |
| `/import-cattle/` | `import_cattle_excel` | AD/MZ | Excel файлаас мал бүртгэх |
| `/changechip/` | `changechip_view` | AD/MZ | Чип/бирк хайх, солих, IDHistory бүртгэх |
| `/bulk_edit_cows/` | `bulk_edit_cows` | AD/MZ | Малын жагсаалт, шүүлт, засах |
| `/mortality_dashboard/` | `mortality_dashboard` | AD/MZ | График тайлан (6 хэсэг) |
| `/add_vet/` | `add_vet_visit` | AD/ME | Vet visit — HealthRecord, Vaccination, Parasite бүртгэх |
| `/other-animal-vet/` | `other_animal_vet_view` | AD/ME | Хонь/ямаа/морины эмнэлгийн бүртгэл |
| `/update_record_status/` | `update_record_status` | AD/ME | AJAX — HealthRecord.status шинэчлэх |
| `/calving-calendar/` | `calving_calendar_view` | AD/ME/MZ | Хээлтэй үнээнүүд, өнгөний дүрэм удирдах |
| `/weight-chart/` | `weight_chart_view` | AD/MZ | Жингийн харьцуулалтын график |
| `/weight-chart/data/` | `weight_chart_data` | AD/MZ | AJAX JSON — Chart.js өгөгдөл |
| `/slaughter-plan/` | `slaughter_plan_view` | AD/MZ | Нядалгаа/борлуулалт товлох |
| `/slaughter-history/` | `slaughter_history_view` | AD/MZ | Хийгдсэн, цуцалсан түүх |
| `/slaughter-done/<pk>/` | `mark_slaughter_done` | AD/MZ | Төлөв: planned → done |
| `/slaughter-cancel/<pk>/` | `cancel_slaughter_plan` | AD/MZ | Төлөв: planned → cancelled |
| `/slaughter-export/` | `export_slaughter_excel` | AD/MZ | Excel экспорт |
| `/certificate/` | `generate_certificate_excel` | AD/MZ | Гэрчилгээний Excel |
| `/audit-log/` | `audit_log_view` | AD | Идэвхийн лог |
| `/duplicate-check/` | `duplicate_check_view` | AD/MZ | Давхардсан чип/бирк |
| `/herds/` | `herd_manage_view` | AD/MZ | Суурь удирдах |
| `/print_mortality_act/<id>/` | `print_mortality_act` | AD/ME | Хорогдлын акт хэвлэх |
| `/exit_act_pdf/<id>/` | `exit_act_pdf` | AD/ME | PDF акт |
| `/bulk-illness-act/` | `bulk_illness_act` | AD/ME | Олон малд нэгэн зэрэг онош тавих |
| `/cow/<id>/health-history/` | `cow_health_history` | AD/ME | Нэг малын эмнэлгийн бүртгэлийн түүх |
| `/cow-search/` | `cow_search_ajax` | Бүгд | AJAX хайлт (чип/бирк) |
| `/profile/` | `profile_edit_view` | Бүгд | Профайл засах |

---

## 4. Тайлангийн Хуудас (`/mortality_dashboard/`)

6 хэсэгтэй тайлан — нэг view функц дотор бүх тооцоолол хийгдэнэ:

### Хэсэг 1: Сүргийн Бүтцийн Шинжилгээ
```python
active_cows = Cow.objects.filter(state__in=['хэвийн', 'хэвийн биш'])
# Насны ангилал:
# Тугал: birth_date >= today - 8 сар
# Бяруу: today-18 сар ≤ birth_date < today-8 сар
# Шүдлэн: today-24 сар ≤ birth_date < today-18 сар
# Насанд хүрсэн: birth_date < today-24 сар
```
DB query: 1 удаа `Cow` уншиж, Python дотор ангилна.

### Хэсэг 2: Үржлийн Үзүүлэлт
```python
Insemination.objects.values('result').annotate(count=Count('id'))
CalvingRecord.objects.filter(status='success').count()
# Тугалах хувь = total_calvings / insem_positive * 100
```

### Хэсэг 3: Эрүүл Мэндийн Үзүүлэлт
```python
HealthRecord.objects.filter(status__in=['sick','treating','quarantine'])
    .values('cattle').distinct().count()
# Вакцинжуулалт: VaccinationRecord-ээс вакцин бүрт хэдэн мал хамрагдсан
```

### Хэсэг 4: Жин ба Өсөлт
```python
# Subquery: мал бүрийн хамгийн сүүлийн жинг нэг query-д авна
lw_sq = WeightLog.objects.filter(cattle=OuterRef('pk')).order_by('-date_measured').values('weight')[:1]
Cow.objects.annotate(last_weight=Subquery(lw_sq)).filter(last_weight__gte=350)
```

### Хэсэг 5: Тугалын Хорогдол
```python
dead_calves = Cow.objects.filter(
    birth_date__gte=today - 8 сар,  # 0-8 сартай тугал
    state='үхсэн'
)
# Шалтгааны статистик: exit_record__reason-оор бүлэглэнэ
```
**Шаардлагатай дата:** `LivestockExit` бичлэгтэй, `birth_date` сүүлийн 8 сарын үхсэн тугалууд.

### Хэсэг 6: Хорогдлын Чиг Хандлага (12 сар)
```python
LivestockExit.objects.filter(date__gte=today - 12 сар)
    .annotate(month=TruncMonth('date'))
    .values('month', 'exit_type').annotate(count=Count('id'))
```
Stacked bar chart: Үхэл / Нядалгаа / Борлуулалт / Гээдэс.

---

## 5. Төллөлтийн Хуанли (`/calving-calendar/`)

```python
# Хээлтэй, төлөөгүй үнээ:
Insemination.objects.filter(
    result='Эерэг',      # \u042d\u0435\u0440\u044d\u0433
    calving__isnull=True  # CalvingRecord байхгүй
)
```

Тооцоолол:
```
days_pregnant   = (today - ins.date).days
months_pregnant = days_pregnant / 30
expected_date   = ins.date + 285 хоног
days_remaining  = expected_date - today
progress        = min(days_pregnant / 285 * 100, 100)
overdue         = days_remaining < 0
near            = 0 ≤ days_remaining ≤ 21
```

Өнгөний дүрэм:
```python
# О(1) хайлт: herd_id → дүрмийн жагсаалт
color_rules = {}  # {herd_id: [HerdPregnancyColor, ...]}
# months_pregnant-ийг month_from ≤ X < month_to-тэй харьцуулна
```

**AJAX POST** `/calving-calendar/` дээр шууд — `X-Requested-With: XMLHttpRequest` header шалгаж `save_color_rule` / `delete_color_rule` action-уудыг боловсруулна.

---

## 6. Vet Visit Хуудас (`/add_vet/`)

Нэг хуудсанд 3 боломж:

### 6.1 Хорогдол (LivestockExit)
```
POST: exit_type, reason, approved_by_vet, witness_malchin, document_no
→ LivestockExit.save() → cow.state = 'үхсэн'
→ write_log(user, 'exit', cow, ...)
```

### 6.2 Вакцин / Туулга
```
POST: vaccine/parasite_ids[] (олон мал нэгэн зэрэг)
→ VaccinationRecord / ParasiteRecord бүртгэгдэнэ
→ write_log(user, 'vet_record', cow, ...)
```

### 6.3 Өвчлөл (HealthRecord)
```
POST: diagnosis, symptoms, treatment, status, follow_up_date
→ HealthRecord.save() → post_save signal → cow.state автоматаар өөрчлөгдөнэ
→ write_log(user, 'vet_record', cow, ...)
```

**Шүүлтүүр:**
- `CowFilter` (django-filter) — суурь, үүлдэр, хүйс, төлөв
- `?only_sick=1` — зөвхөн `state='хэвийн биш'` малыг харуулна

---

## 7. Жингийн График (`/weight-chart/`)

```python
# AJAX: /weight-chart/data/?cow_ids=1,2,3&months=6
WeightLog.objects.filter(
    cattle_id__in=cow_ids,
    date_measured__gte=cutoff
).order_by('cattle_id', 'date_measured')
# Chart.js Line chart-т JSON буцаана
```

---

## 8. Management Command — Тест Дата

```bash
python manage.py seed_test_data
```

**Нэвтрэх мэдээлэл:** нууц үг `test1234`

| Нэр | Роль |
|-----|------|
| admin | AD — Админ |
| malchin | MA — Малчин |
| zuich | MZ — Мал зүйч |
| emch | ME — Малын эмч |
| burtgel | TB — Тоо бүртгэгч |

Бүртгэдэг өгөгдөл: 3 суурь · 3 үүлдэр · 10 үхэр · 7 хээлтүүлэг · 6 өнгөний дүрэм · 4 эрүүл мэндийн бүртгэл · 48 жингийн бүртгэл · 6 бусад мал · 2 нядалгааны төлөвлөгөө · 5 идэвхийн лог

---

## 9. Файлын Бүтэц

```
d:\work\
├── farmfront/
│   ├── settings.py        # DB, INSTALLED_APPS, MEDIA тохиргоо
│   └── urls.py            # Бүх URL маршрутууд
├── cow/
│   ├── models.py          # 16+ загвар + signal
│   ├── views.py           # ~1900 мөр — бүх view функцууд
│   ├── admin.py           # Django admin бүртгэл
│   ├── filters.py         # CowFilter (django-filter)
│   ├── urls.py            # cow/ дотоод URL-ууд
│   ├── templates/
│   │   ├── base.html
│   │   ├── dashboard.html
│   │   ├── calving_calendar.html
│   │   ├── vet_visit.html
│   │   ├── weight_chart.html
│   │   ├── slaughter_plan.html
│   │   ├── slaughter_history.html
│   │   ├── analytics/
│   │   │   └── calf_mortality.html   # График тайлан
│   │   └── ...
│   ├── migrations/
│   │   └── 0001_initial.py ... 0036_*.py
│   └── management/
│       └── commands/
│           └── seed_test_data.py
└── manage.py
```

---

## 10. Чухал Тэмдэглэлүүд

### Монгол Кирилл Кодчилол
Windows консол CP1251 тул `ү`, `ө` зэрэг Монгол-онцлог тэмдэгтүүд алдаа өгнө.  
`views.py`, `models.py` файлд Монгол текстийг шууд бичнэ (UTF-8 файл).  
`seed_test_data.py`-д `stdout.write()` дотор Монгол бичихгүй; DB утгуудыг unicode escape хэлбэрээр хадгална.

### `result='Эерэг'` Онцгой Тохиолдол
- Зөв: `\u042d\u0435\u0440\u044d\u0433` (е = Russian IE \u0435)
- Буруу: `\u042d\u044d\u0440\u044d\u0433` (э = Mongolian E \u044d)
- Эдгээр хоёр нь дэлгэцэнд адилхан харагдах боловч өөр UTF-8 байт → DB шүүлт олдохгүй болно.

### post_save Signal
`HealthRecord` хадгалагдах үед `Cow.state` автоматаар шинэчлэгдэнэ.  
`instance.cattle` нь `None` байж болно (OtherAnimal бүртгэл) → заавал null шалгалт хийнэ.

### AJAX Pattern
Нэг view функц `GET` (хуудас харуулах) болон `POST + X-Requested-With` (AJAX) хоёуланг боловсруулна.  
```python
if request.method == 'POST' and request.headers.get('x-requested-with') == 'XMLHttpRequest':
    # JsonResponse буцаана
```
