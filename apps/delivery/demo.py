"""Demo ma'lumotlar: yuklar, haydovchilar, transport va punktlar.

Faqat is_demo=True yozuvlar o'chiriladi va qayta yaratiladi — foydalanuvchi
kiritgan haqiqiy ma'lumotlarga tegilmaydi.
"""
import random
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .models import Driver, PickupPoint, Shipment, Vehicle

POINTS = [
    ('Toshkent — Chilonzor punkti', "Toshkent sh., Chilonzor tumani, Bunyodkor ko'chasi, 12"),
    ('Toshkent — Yunusobod punkti', "Toshkent sh., Yunusobod tumani, Amir Temur ko'chasi, 108"),
    ('Samarqand punkti', "Samarqand sh., Registon ko'chasi, 5"),
    ("Farg'ona punkti", "Farg'ona sh., Mustaqillik ko'chasi, 21"),
    ('Buxoro punkti', "Buxoro sh., Navoiy ko'chasi, 3"),
]

DRIVERS = [
    'Kamol', 'Hasan', 'Gayrat', 'Dilshod', 'Bobur', 'Sardor', 'Rustam', 'Nodir', 'Mansur',
    'Jasur', 'Akmal', 'Bekzod', 'Sherzod', 'Otabek', 'Aziz', 'Ulugbek', 'Farrux',
]

DESTINATIONS = [
    "Asaka tumani, Alisher Navoiy ko'chasi, 30",
    "Qo'qon tumani, Turkiston ko'chasi, 14",
    "G'ijduvon tumani, Navoiy ko'chasi, 21",
    "Urgut tumani, Mustaqillik ko'chasi, 5",
    "Bektemir tumani, Bektemir ko'chasi, 12",
    "Xiva tumani, Al-Xorazmiy ko'chasi, 9",
    "Shahrisabz tumani, Amir Temur ko'chasi, 3",
    "Zarafshon tumani, Mustaqillik ko'chasi, 17",
    "Chust tumani, Do'stlik ko'chasi, 8",
    "Termiz sh., At-Termiziy ko'chasi, 44",
    "Nukus sh., Berdaq ko'chasi, 19",
    "Jizzax sh., Sharof Rashidov ko'chasi, 7",
]

CATEGORIES = [c for c, _ in Shipment.CATEGORY_CHOICES]

SHIPMENT_COUNT = 32


@transaction.atomic
def reset_demo_data(user=None, seed=42):
    rnd = random.Random(seed)
    now = timezone.now()

    Shipment.objects.filter(is_demo=True).delete()
    Vehicle.objects.filter(is_demo=True).delete()
    Driver.objects.filter(is_demo=True).delete()
    # Haqiqiy yuklar biriktirilgan demo punktlar saqlanib qoladi (PROTECT)
    PickupPoint.objects.filter(is_demo=True, shipments__isnull=True).delete()

    points = []
    for name, address in POINTS:
        point, _ = PickupPoint.objects.get_or_create(
            name=name, defaults={'address': address, 'is_demo': True},
        )
        points.append(point)

    drivers = [
        Driver.objects.create(
            full_name=f'{name} (demo)',
            phone=f'+998 9{i % 10} {100 + i * 7:03d} {10 + i:02d} {20 + i:02d}',
            license_number=f'AF{1000000 + i * 4321}',
            is_demo=True,
        )
        for i, name in enumerate(DRIVERS, start=1)
    ]

    vehicle_types = ['van', 'van', 'truck', 'car']
    vehicles = []
    for i, driver in enumerate(drivers, start=1):
        plate = f'01 DEMO {i:02d}'
        Vehicle.objects.filter(plate_number=plate).delete()
        vehicles.append(Vehicle.objects.create(
            plate_number=plate,
            model=rnd.choice(['Isuzu NPR', 'Damas', 'Labo', 'Gazel Next', 'Cobalt']),
            vehicle_type=vehicle_types[i % len(vehicle_types)],
            capacity_kg=rnd.choice([500, 800, 1500, 3000]),
            driver=driver,
            is_demo=True,
        ))

    statuses = ['new'] * 5 + ['assigned'] * 9 + ['in_transit'] * 9 + ['delivered'] * 7 + ['cancelled'] * 2
    rnd.shuffle(statuses)

    for n in range(1, SHIPMENT_COUNT + 1):
        status = statuses[n - 1]
        idx = rnd.randrange(len(drivers))
        has_driver = status != 'new'
        pickup = now - timedelta(days=rnd.randint(0, 3), hours=rnd.randint(0, 20))
        # Bir qismi ataylab kechikkan: muddati o'tib ketgan, lekin hali yetkazilmagan
        deadline = pickup + timedelta(hours=rnd.choice([6, 12, 24, 36, 48, 72]))
        shipment = Shipment(
            title=f'Demo yuk {n}',
            category=rnd.choice(CATEGORIES),
            destination=rnd.choice(DESTINATIONS),
            recipient_phone=f'+998 90 {200 + n:03d} {n:02d} {n:02d}',
            weight_kg=rnd.choice([1.5, 3, 7.2, 12, 25, 48]),
            point=rnd.choice(points),
            registered_by=user,
            driver=drivers[idx] if has_driver else None,
            vehicle=vehicles[idx] if has_driver else None,
            pickup_at=pickup,
            deadline=deadline,
            status=status,
            is_demo=True,
        )
        shipment.save()
        # created_at bo'yicha tartib SH raqamiga mos bo'lsin
        Shipment.objects.filter(pk=shipment.pk).update(created_at=now - timedelta(minutes=SHIPMENT_COUNT - n))

    return {'shipments': SHIPMENT_COUNT, 'drivers': len(drivers), 'vehicles': len(vehicles), 'points': len(points)}
