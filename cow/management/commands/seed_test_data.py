import random
from datetime import date, timedelta
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Seed test data for all features'

    def handle(self, *args, **options):
        from cow.models import (
            Users, Herd, Breed, Color, Cow, SireGroup,
            Insemination, CalvingRecord, WeightLog,
            Diagnosis, Vaccine, Parasite,
            HealthRecord, VaccinationRecord, ParasiteRecord,
            OtherAnimal, HerdPregnancyColor,
            SlaughterSalePlan, AuditLog,
        )
        w = self.stdout.write
        ok = lambda s: w(self.style.SUCCESS(s))
        today = date.today()

        # Mongolian constants stored as unicode escapes (file stays ASCII-safe)
        KHN = '\u0445\u044d\u0432\u0438\u0439\u043d'
        KHB = '\u0445\u044d\u0432\u0438\u0439\u043d \u0431\u0438\u0448'
        EM  = '\u042d\u043c'
        ER  = '\u042d\u0440'
        em2 = '\u044d\u043c'
        er2 = '\u044d\u0440'
        POS = '\u042d\u0435\u0440\u044d\u0433'
        SH  = '\u0445\u043e\u043d\u044c'
        GO  = '\u044f\u043c\u0430\u0430'
        HO  = '\u043c\u043e\u0440\u044c'

        w('Seeding test data...')

        # 1. USERS
        users = {}
        for uname, role, fname, lname in [
            ('admin',   'AD', 'Admin',     'System'),
            ('malchin', 'MA', 'Dorj',      'Gantulga'),
            ('zuich',   'MZ', 'Narantuya', 'Batsukh'),
            ('emch',    'ME', 'Bold',      'Enkhbayar'),
            ('burtgel', 'TB', 'Suvd',      'Unurbayar'),
        ]:
            u, _ = Users.objects.get_or_create(username=uname, defaults={
                'role': role, 'first_name': fname, 'last_name': lname,
                'phone': f'9{random.randint(1000000,9999999)}',
                'gender': random.choice(['M', 'F']),
                'birth_date': date(random.randint(1975,1995), random.randint(1,12), random.randint(1,28)),
                'is_active': True,
            })
            u.set_password('test1234')
            u.save()
            users[role] = u
        ok('[1] 5 users  (password: test1234)')

        # 2. HERDS
        herds = []
        for hname, hloc in [
            ('Otgon suuri', 'South'),
            ('Ganbatar suuri', 'North'),
            ('Nariin suuri', 'East'),
        ]:
            h, _ = Herd.objects.get_or_create(name=hname, defaults={'location': hloc})
            h.herders.add(users['MA'])
            herds.append(h)
        ok('[2] 3 herds')

        # 3. BREEDS & COLORS
        breeds = [
            Breed.objects.get_or_create(name=n, defaults={'origin': o, 'description': ''})[0]
            for n, o in [('Kazakh','Kazakhstan'),('Simmental','Switzerland'),('Khailag','Mongolia')]
        ]
        colors = [
            Color.objects.get_or_create(name=n, defaults={'description': ''})[0]
            for n in ['Red','Black','White','Spotted','Brown']
        ]
        ok('[3] 3 breeds, 5 colors')

        # 4. SIRE GROUP
        sg, _ = SireGroup.objects.get_or_create(name='Main Sire Group', defaults={'description': 'Test'})

        # 5. COWS
        cows = []
        for chip, birk, g, hi, bri, ci, st, boff in [
            ('CH001','B001',EM,0,0,0,KHN, -900),
            ('CH002','B002',EM,0,1,1,KHN, -730),
            ('CH003','B003',EM,0,2,2,KHB, -600),
            ('CH004','B004',EM,1,0,3,KHN, -800),
            ('CH005','B005',EM,1,1,4,KHN, -750),
            ('CH006','B006',EM,1,2,0,KHB, -500),
            ('CH007','B007',EM,2,0,1,KHN,-1100),
            ('CH008','B008',EM,2,1,2,KHN, -950),
            ('CH009','B009',ER,0,0,3,KHN,-1200),
            ('CH010','B010',EM,2,2,4,KHN, -680),
        ]:
            c, _ = Cow.objects.get_or_create(chip=chip, defaults={
                'birk': birk, 'gender': g,
                'herd': herds[hi], 'breed': breeds[bri], 'color': colors[ci],
                'state': st, 'birth_date': today + timedelta(days=boff),
            })
            cows.append(c)
        sg.bulls.add(cows[8])
        ok('[5] 10 cows (2 sick state, 1 bull)')

        # 6. WEIGHT LOGS
        for cow in cows[:8]:
            base = random.randint(200, 320)
            for i in range(6):
                WeightLog.objects.get_or_create(
                    cattle=cow, date_measured=today - timedelta(days=30 * i),
                    defaults={'weight': base + (6 - i) * random.randint(2, 8)}
                )
        ok('[6] 48 weight entries (8 cows x 6 months)')

        # 7. INSEMINATIONS
        for cidx, ma in [(0,7),(1,6),(3,4),(4,2),(6,10),(7,3)]:
            Insemination.objects.get_or_create(
                cow=cows[cidx], date=today - timedelta(days=30 * ma),
                defaults={'insemination_type': 'natural', 'sire_group': sg, 'result': POS}
            )
        ins, _ = Insemination.objects.get_or_create(
            cow=cows[9], date=today - timedelta(days=400),
            defaults={'insemination_type': 'natural', 'sire_group': sg, 'result': POS}
        )
        CalvingRecord.objects.get_or_create(breeding_event=ins, defaults={
            'mother': cows[9], 'calving_date': today - timedelta(days=115), 'status': 'success'
        })
        ok('[7] 6 pregnant (1 overdue) + 1 already calved')

        # 8. PREGNANCY COLOR RULES
        for hrd, mf, mt, clr, lbl in [
            (herds[0], 0,  3,  '#3b82f6', 'Early'),
            (herds[0], 3,  6,  '#22c55e', 'Mid'),
            (herds[0], 6,  10, '#ef4444', 'Late'),
            (herds[1], 0,  5,  '#a855f7', 'First half'),
            (herds[1], 5,  10, '#f97316', 'Second half'),
            (herds[2], 0,  10, '#14b8a6', 'All'),
        ]:
            HerdPregnancyColor.objects.get_or_create(
                herd=hrd, month_from=mf, month_to=mt,
                defaults={'color': clr, 'label': lbl}
            )
        ok('[8] 6 color rules (3+2+1 per herd)')

        # 9. DIAGNOSES, VACCINES, PARASITES
        diagnoses = [
            Diagnosis.objects.get_or_create(name=n, defaults={'description': d})[0]
            for n, d in [
                ('Pneumonia','Respiratory'), ('Intestinal infection','Bacterial'),
                ('Wound','External'), ('Internal parasites','Parasites'),
            ]
        ]
        vaccines = [
            Vaccine.objects.get_or_create(name=n, defaults={'manufacturer': m})[0]
            for n, m in [
                ('FMD Vaccine','Monpharm'), ('Leptospirosis','Rosagrobio'), ('Brucellosis','Monpharm'),
            ]
        ]
        parasites = [
            Parasite.objects.get_or_create(name=n, defaults={'manufacturer': m})[0]
            for n, m in [('Albendazole','Monpharm'), ('Ivermectin','Merck')]
        ]
        ok('[9] 4 diagnoses, 3 vaccines, 2 parasites')

        # 10. HEALTH RECORDS
        vet = users['ME']
        HealthRecord.objects.get_or_create(cattle=cows[2], status='sick', defaults={
            'diagnosis': diagnoses[0], 'symptoms': 'Coughing, fever', 'treatment': 'Antibiotics',
            'discovered_date': today - timedelta(days=3), 'follow_up_date': today + timedelta(days=4),
        })
        HealthRecord.objects.get_or_create(cattle=cows[5], status='treating', defaults={
            'diagnosis': diagnoses[1], 'symptoms': 'Diarrhea', 'treatment': 'Saline',
            'discovered_date': today - timedelta(days=7), 'follow_up_date': today + timedelta(days=2),
        })
        HealthRecord.objects.get_or_create(cattle=cows[0], status='recovered', defaults={
            'diagnosis': diagnoses[2], 'symptoms': 'Leg wound', 'treatment': 'Iodine+bandage',
            'discovered_date': today - timedelta(days=30), 'recovered_date': today - timedelta(days=10),
        })
        HealthRecord.objects.get_or_create(cattle=cows[1], status='treating', defaults={
            'diagnosis': diagnoses[3], 'symptoms': 'Weight loss', 'treatment': 'Deworming',
            'discovered_date': today - timedelta(days=20), 'follow_up_date': today - timedelta(days=3),
        })
        ok('[10] 4 health records (2 active, 1 recovered, 1 overdue follow-up)')

        # 11. VACCINATION RECORDS
        for i, cow in enumerate(cows[:6]):
            if i % 2 == 0:
                VaccinationRecord.objects.get_or_create(cattle=cow, vaccine=vaccines[0], defaults={
                    'vaccinated_date': today - timedelta(days=60), 'dose': '5ml', 'recorded_by': vet,
                })
            VaccinationRecord.objects.get_or_create(cattle=cow, vaccine=vaccines[1], defaults={
                'vaccinated_date': today - timedelta(days=90), 'dose': '3ml', 'recorded_by': vet,
            })
        ok('[11] vaccination records (odd cows missing vaccines[0] -> filter test)')

        # 12. PARASITE RECORDS
        for i, cow in enumerate(cows[:5]):
            if i % 2 == 0:
                ParasiteRecord.objects.get_or_create(cattle=cow, drug_name=parasites[0], defaults={
                    'treated_date': today - timedelta(days=45), 'next_due_date': today + timedelta(days=45),
                    'dose': '1ml/kg', 'recorded_by': vet,
                })
        ok('[12] parasite records (odd cows untreated -> filter test)')

        # 13. OTHER ANIMALS
        other_animals = []
        for sp, tag, hi, gk, yr, sk in [
            (SH,'H001',0,em2,2021,KHN), (SH,'H002',0,em2,2022,KHB),
            (GO,'Y001',1,em2,2020,KHN), (GO,'Y002',1,er2,2021,KHN),
            (HO,'M001',2,er2,2018,KHN), (HO,'M002',2,em2,2019,KHN),
        ]:
            a, _ = OtherAnimal.objects.get_or_create(tag_no=tag, defaults={
                'species': sp, 'herd': herds[hi], 'gender': gk, 'birth_year': yr, 'state': sk,
            })
            other_animals.append(a)
        HealthRecord.objects.get_or_create(other_animal=other_animals[1], status='sick', defaults={
            'diagnosis': diagnoses[0], 'symptoms': 'Coughing', 'treatment': 'Antibiotics',
            'discovered_date': today - timedelta(days=5),
        })
        VaccinationRecord.objects.get_or_create(
            other_animal=other_animals[0], vaccine=vaccines[0],
            defaults={'vaccinated_date': today - timedelta(days=30), 'dose': '2ml'}
        )
        ok('[13] 6 other animals (sheep x2, goat x2, horse x2)')

        # 14. SLAUGHTER PLANS
        admin = users['AD']
        SlaughterSalePlan.objects.get_or_create(cow=cows[7], status='planned', defaults={
            'action_type': 'SLAUGHTER', 'scheduled_date': today + timedelta(days=14),
            'price': 1800000, 'notes': 'Ready weight', 'created_by': admin,
        })
        SlaughterSalePlan.objects.get_or_create(cow=cows[6], status='planned', defaults={
            'action_type': 'LIVE_SALE', 'scheduled_date': today + timedelta(days=30),
            'price': 2200000, 'notes': 'Buyer found', 'created_by': admin,
        })
        ok('[14] 2 slaughter/sale plans')

        # 15. AUDIT LOGS
        for usr, act, cow, det in [
            (users['AD'], 'vet_record',     cows[0], 'Health record added'),
            (users['ME'], 'vet_record',     cows[2], 'Pneumonia diagnosed'),
            (users['ME'], 'vet_record',     cows[5], 'Intestinal treated'),
            (users['AD'], 'slaughter_plan', cows[7], 'Slaughter scheduled'),
            (users['MA'], 'herd_move',      cows[3], 'Moved to north herd'),
        ]:
            AuditLog.objects.get_or_create(
                user=usr, action=act, cow=cow, details=det,
                defaults={'cow_repr': str(cow.birk or cow.chip or cow.pk)}
            )
        ok('[15] 5 audit log entries')

        w('=' * 55)
        ok('All test data created successfully!')
        w('Login credentials (password: test1234):')
        w('  admin   -> ADMIN')
        w('  malchin -> HERDER')
        w('  zuich   -> LIVESTOCK SPECIALIST')
        w('  emch    -> VET')
        w('  burtgel -> RECORDS CLERK')
        w('Test URLs:')
        w('  /calving-calendar/ -> 6 pregnant (1 overdue), color rules per herd')
        w('  /add_vet/          -> 2 sick cows; vaccine & parasite filters work')
        w('  /weight-chart/     -> 8 cows x 6 weight points each')
        w('  /other-animal-vet/ -> sheep x2, goat x2, horse x2')
        w('  /slaughter-plan/   -> 2 plans')
        w('  /audit-log/        -> 5 entries')
