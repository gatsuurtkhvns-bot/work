# МАА Систем — Тайлан хэсгийн бичиг баримт

**Хуудас:** `/mortality_dashboard/`  
**View функц:** `mortality_dashboard` — `cow/views.py`  
**Template:** `cow/templates/analytics/calf_mortality.html`  
**Эрх:** AD (Админ), MZ (Мал зүйч)

---

## Ерөнхий тойм

Тайлан хуудас нь **7 бүлэг** chart болон KPI карт агуулдаг. Хуудас нэг удаа ачаалагдахад Django view нь бүх тооцоог гүйцэтгэж, Chart.js-д зориулсан JSON өгөгдлийг template-д дамжуулна. Chart.js `4.4.0` хувилбарыг CDN-ээс ачаалдаг.

```
GET /mortality_dashboard/
    ↓
mortality_dashboard() view
    ↓ 7 бүлгийн тооцоо
    ↓ context dict → template
calf_mortality.html
    ↓ json_script тагууд → JavaScript
Chart.js графикууд
```

---

## Бүлэг 1 — Сүргийн бүтцийн шинжилгээ

### Зорилго
Идэвхтэй малын насны бүтэц, хүйсийн харьцаа, үүлдрийн тархалтыг харуулна.

### Өгөгдлийн эх үүсвэр
- **Загвар:** `Cow` (state = 'хэвийн' эсвэл 'хэвийн биш')
- **Талбарууд:** `herd__name`, `birth_date`, `gender`, `breed__name`

### Тооцооллын арга
```python
# НЭГДМЭЛ query — N+1 байхгүй
cow_rows = active_cows.select_related('herd','breed').values(
    'herd__name','birth_date','gender','breed__name'
)

# Python-д нэг давталтаар гурван тоолуурт ангилна
for row in cow_rows:
    # Нас → 4 бүлэг
    if   bd >= cutoff_tugal:    age_by_herd[herd][0] += 1   # 0–8 сар
    elif bd >= cutoff_byaruu:   age_by_herd[herd][1] += 1   # 8–18 сар
    elif bd >= cutoff_shudlen:  age_by_herd[herd][2] += 1   # 18–24 сар
    else:                       age_by_herd[herd][3] += 1   # 24+ сар
    # Хүйс
    gender_by_herd[herd][0 if row['gender']=='Эр' else 1] += 1
    # Үүлдэр
    breed_tally[row['breed__name']] += 1
```

### Насны бүлгийн хязгаар
| Бүлэг | Нас | Огноон хязгаар |
|---|---|---|
| Тугал | 0–8 сар | `today - 8 сар` ≤ `birth_date` |
| Бяруу | 8–18 сар | `today - 18 сар` ≤ `birth_date` < `today - 8 сар` |
| Шүдлэн | 18–24 сар | `today - 24 сар` ≤ `birth_date` < `today - 18 сар` |
| Насанд хүрсэн | 24+ сар | `birth_date` < `today - 24 сар` |

### Графикууд
| ID | Төрөл | Тайлбар |
|---|---|---|
| `ageStructChart` | Stacked bar | Насны бүтэц сүргээр (5+ сүрэг → хэвтээ) |
| `genderChart` | Grouped bar | Эр/эм харьцаа сүргээр |
| `breedDistChart` | Doughnut | Үүлдрийн хувь (нийт малд эзлэх) |

---

## Бүлэг 2 — Үржлийн үзүүлэлт

### Зорилго
Хээлтүүлгийн амжилт болон тугалах хувийг харуулна.

### Өгөгдлийн эх үүсвэр
- **Загварууд:** `Insemination`, `CalvingRecord`
- **Чухал талбарууд:** `Insemination.result` (Эерэг/Сөрөг/Хүлээгдэж буй), `CalvingRecord.status`, `CalvingRecord.calving_date`

### Тооцооллын арга

**Хээлтүүлгийн үр дүн:**
```python
insem_result_map = dict(
    Insemination.objects.values_list('result').annotate(c=Count('id'))
)
insem_positive = insem_result_map.get('Эерэг', 0)
insem_negative = insem_result_map.get('Сөрөг', 0)
insem_pending  = insem_result_map.get('Хүлээгдэж буй', 0)
```

**Тугалах хувь:**
```python
total_calvings = CalvingRecord.objects.filter(status='success').count()
calving_rate   = round(total_calvings / insem_positive * 100, 1)
# Тайлбар: эерэг хээлтүүлгийн хэдэн хувь нь амжилттай тугаллав
```

**Сараар тугалын тоо (сүүлийн 12 сар):**
```python
calves_by_month = CalvingRecord.objects.filter(
    calving_date__gte=today - relativedelta(months=12),
    status='success'
).annotate(month=TruncMonth('calving_date')).values('month').annotate(count=Count('id'))

# Хоосон сарыг 0-р нөхнө — 12 сарын бүрэн цуваа үүсгэнэ
for i in range(12):
    m = today - relativedelta(months=11-i)
    monthly_data.append(calves_dict.get(m.strftime('%Y-%m'), 0))
```

### Графикууд
| ID | Төрөл | Тайлбар |
|---|---|---|
| `insemDoughnut` | Doughnut | Эерэг🟢 / Сөрөг🔴 / Хүлээгдэж буй🟡 |
| `calvingLineChart` | Line | Сарын тугалын тоо (12 сар, хоосон сар = 0) |

---

## Бүлэг 3 — Эрүүл мэндийн үзүүлэлт

### Зорилго
Одоогийн өвчлөлийн байдал, вакцинжуулалтын хамрах хувийг харуулна.

### Өгөгдлийн эх үүсвэр
- **Загварууд:** `HealthRecord`, `VaccinationRecord`
- **Чухал талбарууд:** `HealthRecord.status` (sick/treating/quarantine), `VaccinationRecord.vaccine`, `VaccinationRecord.cattle`

### Тооцооллын арга

**Өвчлөлийн хувь:**
```python
sick_active = HealthRecord.objects.filter(
    status__in=['sick','treating','quarantine'],
    cattle__state__in=['хэвийн','хэвийн биш']
).values('cattle').distinct().count()
# Нэг мал олон бүртгэлтэй байж болох тул distinct() зайлшгүй
illness_rate = round(sick_active / active_total * 100, 1)
```

> **Санамж:** `Cow.state = 'хэвийн биш'` нь автоматаар тохируулагддаг — `HealthRecord` хадгалагдах үед `post_save` signal ажиллана (`cow/models.py` доорх `handle_cow_status_on_health_record`).

**Вакцинжуулалтын хамрах хувь:**
```python
vacc_coverage = VaccinationRecord.objects.values('vaccine__name').annotate(
    cattle_count=Count('cattle', distinct=True)  # нэг малыг дахин тоолохгүй
).order_by('-cattle_count')
```

**Өвчлөлийн онош (top-10):**
```python
HealthRecord.objects.exclude(diagnosis__isnull=True)
    .values('diagnosis__name').annotate(count=Count('id')).order_by('-count')[:10]
```

### Өвчлөлийн хувийн өнгийн кодлол
| Хувь | Өнгө | Утга |
|---|---|---|
| > 10% | 🔴 Улаан | Шаардлагатай хариу арга хэмжээ |
| 5–10% | 🟠 Шар | Анхааруулга |
| < 5% | 🟢 Ногоон | Хэвийн |

### Графикууд
| ID | Төрөл | Тайлбар |
|---|---|---|
| `illnessDoughnut` | Doughnut | Өвчтэй🔴 / Эрүүл🟢 харьцаа |
| `diagChart` | Horizontal bar | Оношоор задалсан (top-10, `indexAxis:'y'`) |
| `vaccChart` | Horizontal bar | Вакцин тус бүрээр хэдэн мал хамрагдсан |

---

## Бүлэг 4 — Жин ба өсөлт

### Зорилго
Малын жингийн дундаж, чиг хандлага болон махны үйлдвэрт бэлэн байдлыг харуулна.

### Өгөгдлийн эх үүсвэр
- **Загварууд:** `WeightLog`, `Cow`
- **Чухал талбарууд:** `WeightLog.weight`, `WeightLog.date_measured`, `WeightLog.cattle`

### Тооцооллын арга

**Дундаж жин сүргээр:**
```python
lw_sq = WeightLog.objects.filter(cattle=OuterRef('pk')).order_by('-date_measured').values('weight')[:1]
# Subquery: мал бүрийн ХАМГИЙН СҮҮЛИЙН жинг авна

avg_by_herd = Cow.objects.filter(state__in=['хэвийн','хэвийн биш'])
    .annotate(lw=Subquery(lw_sq))
    .filter(lw__isnull=False)   # жингийн бүртгэлгүй малыг хасна
    .values('herd__name').annotate(avg_w=Avg('lw'))
```

**Жингийн чиг хандлага (12 сар):**
```python
wt_trend = WeightLog.objects.filter(date_measured__gte=today - relativedelta(months=12))
    .annotate(month=TruncMonth('date_measured'))
    .values('month').annotate(avg_w=Avg('weight'))
# Тухайн сарын БҮРЭН ДУНДАЖ (бүх малын бүх жинг нэгтгэнэ)
# Хоосон сар → None → Chart.js дээр gap (тасархай шугам)
```

**350кг+ малын хувь сүргээр:**
```python
# slaughter_ready_qs — Subquery-р сүүлийн жин ≥ 350 шүүсэн queryset
sl_dict      = { herd: count for herd in slaughter_by_herd }
total_by_herd= dict(Cow.objects.filter(...).values_list('herd__name').annotate(c=Count('id')))
ready_pct    = round(sl_dict.get(herd,0) / total * 100, 1)
```

### Графикууд
| ID | Төрөл | Тайлбар |
|---|---|---|
| `avgWeightChart` | Bar | Дундаж жин сүргээр (кг) |
| `weightTrendChart` | Line | Сарын дундаж жингийн чиг хандлага (`spanGaps:false`) |
| `readyPctChart` | Bar | 350кг+ малын хувь сүргээр (%), max 100 |

---

## Бүлэг 5 — Малын хэрэглэгдэх байдал

### Зорилго
Махны үйлдвэрт бэлэн мал болон сувай малын байдлыг харуулна.

### Өгөгдлийн эх үүсвэр
- **Загварууд:** `Cow`, `WeightLog`, `CalvingRecord`

### Тооцооллын арга

**Махны үйлдвэрт бэлэн (≥ 350 кг):**
```python
latest_weight_sq = WeightLog.objects.filter(cattle=OuterRef('pk'))
    .order_by('-date_measured').values('weight')[:1]

slaughter_ready = Cow.objects.filter(state__in=['хэвийн','хэвийн биш'])
    .annotate(last_weight=Subquery(latest_weight_sq))
    .filter(last_weight__gte=350)
```

**Сувай малын хувь (36+ сарын эм, 2 жилд тугаллаагүй):**
```python
adult_females = Cow.objects.filter(gender='Эм', birth_date__lte=three_years_ago, ...)
barren = adult_females.annotate(
    last_calf=Max('calves_from_mother__birth_date')
).filter(
    Q(last_calf__lt=two_years_ago) | Q(last_calf__isnull=True)  # хэзээ ч тугаллаагүй
)
barren_pct = round(barren_count / total_adult_female * 100, 1)
```

### Графикууд
| ID | Төрөл | Тайлбар |
|---|---|---|
| `slaughterChart` | Bar | Бэлэн мал сүргээр (5+ сүрэг → хэвтээ) |
| `barrenDoughnut` | Doughnut | Сувай🟠 / Хэвийн🟢 харьцаа |
| `barrenHerdChart` | Bar | Сувай мал сүргээр |

---

## Бүлэг 6 — Хорогдлын чиг хандлага

### Зорилго
Сүүлийн 12 сарын хорогдлын тренд болон төрлөөр задаргааг харуулна.

### Өгөгдлийн эх үүсвэр
- **Загвар:** `LivestockExit`
- **Чухал талбарууд:** `exit_type` (DEATH/SLAUGHTER/SALE/LOST), `date`

### Тооцооллын арга

```python
# Нийт хорогдол сараар
exit_monthly = LivestockExit.objects.filter(date__gte=today - relativedelta(months=12))
    .annotate(month=TruncMonth('date'))
    .values('month').annotate(count=Count('id'))

# Хорогдлын төрлөөр задаргаа
exit_type_rows = LivestockExit.objects.filter(date__gte=...)
    .annotate(month=TruncMonth('date'))
    .values('month','exit_type').annotate(count=Count('id'))

# defaultdict(dict)-д төрлөөр + сараар хадгалж JSON болгоно
exit_stacked_json = json.dumps([
    { 'label': 'Үхэл',       'data': [...], 'backgroundColor': '#f87171' },
    { 'label': 'Нядалгаа',   'data': [...], 'backgroundColor': '#fb923c' },
    { 'label': 'Борлуулалт', 'data': [...], 'backgroundColor': '#4ade80' },
    { 'label': 'Гээдэс',     'data': [...], 'backgroundColor': '#94a3b8' },
])
```

### `LivestockExit.exit_type` утгууд
| Код | Монгол нэр | Chart өнгө |
|---|---|---|
| `DEATH` | Хорогдол (Үхсэн) | 🔴 `#f87171` |
| `SLAUGHTER` | Нядалгаа (Махны үйлдвэр) | 🟠 `#fb923c` |
| `SALE` | Борлуулалт | 🟢 `#4ade80` |
| `LOST` | Гээгдсэн/Алга болсон | ⚪ `#94a3b8` |

### Графикууд
| ID | Төрөл | Тайлбар |
|---|---|---|
| `mortMonthlyChart` | Bar | Нийт хорогдол сараар |
| `exitStackedChart` | Stacked bar | Хорогдлын төрлөөр давхарласан |

---

## Бүлэг 7 — Нядалгаа / Борлуулалт

### Зорилго
`SlaughterSalePlan` модулийн товлолт болон хийгдсэн байдал, орлогыг харуулна.

### Өгөгдлийн эх үүсвэр
- **Загвар:** `SlaughterSalePlan`
- **Чухал талбарууд:** `status` (planned/done/cancelled), `action_type` (SLAUGHTER/LIVE_SALE), `actual_date`, `price`

### Тооцооллын арга

```python
# Статусаар тоолох
plan_status = dict(SlaughterSalePlan.objects.values_list('status').annotate(c=Count('id')))

# Хийгдсэн байдлаар төрлөөр
done_type = dict(
    SlaughterSalePlan.objects.filter(status='done')
    .values_list('action_type').annotate(c=Count('id'))
)

# Сарын орлого — зөвхөн actual_date тохируулсан, үнэ бүртгэгдсэн бичлэгүүд
revenue_rows = SlaughterSalePlan.objects.filter(
    status='done',
    actual_date__gte=today - relativedelta(months=12),
    price__isnull=False
).annotate(month=TruncMonth('actual_date'))
 .values('month').annotate(total=Sum('price'))
```

### Графикууд
| ID | Төрөл | Тайлбар |
|---|---|---|
| `planStatusDoughnut` | Doughnut | Товлосон🟡 / Хийгдсэн🟢 / Цуцалсан⚪ |
| `revenueLineChart` | Line | Сарын борлуулалтын орлого (₮) |

---

## Бүлэг 8 — Тугалын хорогдлын шинжилгээ (огноон шүүлтүүртэй)

### Зорилго
Тугалын (0–8 сарын) хорогдлыг огноон хязгаараар шүүж шалтгаан, сүрэг, үүлдрээр задална.

### Огноон шүүлтүүр
URL параметр `?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD` дамжуулбал `LivestockExit.date` талбараар шүүнэ. Хоосон бол бүх огноог харуулна.

```python
dead_calves = Cow.objects.filter(birth_date__gte=today - relativedelta(months=8), state='үхсэн')
if start_date and end_date:
    dead_calves = dead_calves.filter(exit_record__date__range=[start_date, end_date])
```

### Графикууд
| ID | Төрөл | Тайлбар |
|---|---|---|
| `reasonChart` | Doughnut | Хорогдлын шалтгаан |
| `herdChart` | Bar | Малчны сүргээр |
| `breedChart` | Pie | Үүлдрээр |

---

## Template-н бүтэц

```
calf_mortality.html
├── {% extends 'base.html' %}
├── {% block content %}
│   ├── <script src="chart.js@4.4.0">      ← block дотор тул render хийгдэнэ
│   ├── Бүлэг 1–8 HTML (canvas тагууд)
│   ├── {{ var|json_script:"id" }} тагууд  ← XSS-аас хамгаалсан Django аргачлал
│   ├── <script id="..." type="application/json">{{ json|safe }}</script>
│   └── <script> Chart.js initialization </script>
└── {% endblock %}
```

> **Чухал:** `json_script` тагийг `{% block content %}` **дотор** байршуулсан байх ёстой. `{% endblock %}` гадна байрлуулбал Django render хийхгүй тул графикууд хоосон харагдана.

### JSON дата дамжуулах хоёр арга

| Арга | Хэрэглэх тохиолдол | Жишээ |
|---|---|---|
| `\|json_script:"id"` | Энгийн list, тоо, string | `{{ month_labels\|json_script:"month-labels" }}` |
| `type="application/json"` | Нарийн dict/nested object | `{{ age_datasets_json\|safe }}` |

### JavaScript-д уншиж авах
```javascript
// json_script тагаас
const getData = (id) => JSON.parse(document.getElementById(id).textContent);
const labels  = getData('month-labels');

// application/json тагаас
const datasets = JSON.parse(document.getElementById('age-datasets-json').textContent);
```

---

## Өгөгдлийн сангийн query-ийн оновчлол

| Асуудал | Шийдэл |
|---|---|
| Сүрэг бүрт тусдаа query хийх (N+1) | Нэг `.values()` query-д `select_related` ашиглаж Python-д боловсруулна |
| Мал бүрийн сүүлийн жин | `Subquery(WeightLog.filter(cattle=OuterRef('pk')).order_by('-date_measured').values('weight')[:1])` |
| Сарын хоосон цэгүүд | `dict.get(key, 0)` ашиглан 12 сарын бүрэн цуваа гараараа үүсгэнэ |
| Ижил queryset давтан хэрэглэх | `slaughter_ready_qs` нь section 4 болон 5-д хоёуланд хэрэглэгдэнэ — дахин тооцохгүй |

---

## Ашигласан загварууд (Models)

| Загвар | Бүлэг | Чухал талбар |
|---|---|---|
| `Cow` | 1, 4, 5 | `state`, `birth_date`, `gender`, `herd`, `breed` |
| `WeightLog` | 4, 5 | `weight`, `date_measured`, `cattle` |
| `Insemination` | 2 | `result` |
| `CalvingRecord` | 2 | `calving_date`, `status` |
| `HealthRecord` | 3 | `status`, `diagnosis`, `cattle` |
| `VaccinationRecord` | 3 | `vaccine`, `cattle` |
| `LivestockExit` | 6, 8 | `exit_type`, `date` |
| `SlaughterSalePlan` | 7 | `status`, `action_type`, `actual_date`, `price` |
