from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.text import slugify

from accounts.models import Institution
from catalog.models import Category, Listing, ListingImage

User = get_user_model()

INSTITUTIONS = [
    ('University of Nairobi', 'university', 'Nairobi', 'Nairobi'),
    ('Kenyatta University', 'university', 'Kiambu', 'Kahawa'),
    ('JKUAT', 'university', 'Kiambu', 'Juja'),
    ('Moi University', 'university', 'Uasin Gishu', 'Eldoret'),
    ('Kenya Medical Training College', 'college', 'Nairobi', 'Nairobi'),
    ('Nairobi Technical Training Institute', 'tvet', 'Nairobi', 'Nairobi'),
    ('Eldoret National Polytechnic', 'polytechnic', 'Uasin Gishu', 'Eldoret'),
]

CATEGORIES = [
    'Textbooks & Notes',
    'Electronics & Laptops',
    'Hostel & Furniture',
    'Kitchen & Appliances',
    'Clothing & Shoes',
    'Bicycles & Gear',
    'Tutoring & Academic Help',
    'Laundry & Errands',
]

DEMO_USERS = [
    ('brian.kamau@students.uonbi.ac.ke', 'Brian', 'Kamau', '254712345001', True, 'University of Nairobi'),
    ('faith.wanjiku@ku.ac.ke', 'Faith', 'Wanjiku', '254712345002', True, 'Kenyatta University'),
    ('kevin.omondi@students.jkuat.ac.ke', 'Kevin', 'Omondi', '254712345003', True, 'JKUAT'),
    ('mercy.chebet@mu.ac.ke', 'Mercy', 'Chebet', '254712345004', True, 'Moi University'),
    ('dennis.kiprop@gmail.com', 'Dennis', 'Kiprop', '254712345005', False, 'Eldoret National Polytechnic'),
    ('amina.hassan@gmail.com', 'Amina', 'Hassan', '254712345006', False, 'Nairobi Technical Training Institute'),
]

DEMO_IMAGE_URL = 'https://res.cloudinary.com/demo/image/upload/v1312461204/sample.jpg'

# Replace each category URL below with a real product photo uploaded to your
# Cloudinary account (e.g. comradesoko/demo/<category>.jpg) and re-run `seed_demo`.
CATEGORY_IMAGE_URLS = {
    'Textbooks & Notes':'https://res.cloudinary.com/lzef0jxp/image/upload/v1797229361/40847ebe-13ef-4536-8197-f7d0f57def95.a313b1b1971b69238bb69871568580c5.jpg',
    'Electronics & Laptops': 'https://res.cloudinary.com/lzef0jxp/image/upload/v1797229658/dell_252014S_252001.jpg',
    'Hostel & Furniture': 'https://res.cloudinary.com/lzef0jxp/image/upload/v1797229849/1000w_q95.jpg',
    'Kitchen & Appliances': 'https://res.cloudinary.com/lzef0jxp/image/upload/v1797230068/Top-Small-Kitchen-Appliances.jpg',
    'Clothing & Shoes': 'https://res.cloudinary.com/lzef0jxp/image/upload/v1797230109/26Flip_Fashion_Holiday_24937_QD-HR-MOB_EN_1125x1500.jpg',
    'Bicycles & Gear': 'https://res.cloudinary.com/lzef0jxp/image/upload/v1797230869/people-africa-5909030.jpg',
    'Tutoring & Academic Help': 'https://res.cloudinary.com/lzef0jxp/image/upload/v1797230220/145314-b07429aa-39cb-4e69-9d0e-a9ce391df7f1.png',
    'Laundry & Errands': 'https://res.cloudinary.com/lzef0jxp/image/upload/v1797230299/laundry-service-flyer-design-template-3a0ff63e6e25fdd17aba4c6bf1285feb_screen.jpg',
}

LISTING_TEMPLATES = [
    # Fresher Essentials (15)
    ('3x6 High-Density Hostel Mattress', 'Hostel & Furniture', 'goods', 'for_sale', 'fresher_essentials', 3200, 'good', 'Mamlaka Hostel Gate'),
    ('Single-Plate Induction Cooker', 'Kitchen & Appliances', 'goods', 'for_sale', 'fresher_essentials', 2400, 'like_new', 'Main Gate, Juja'),
    ('Casio fx-991EX Scientific Calculator', 'Textbooks & Notes', 'goods', 'for_sale', 'fresher_essentials', 1600, 'like_new', 'KMTC Main Entrance'),
    ('6-Socket Extension Cable (Surge Protected)', 'Electronics & Laptops', 'goods', 'for_sale', 'fresher_essentials', 850, 'new', 'Kahawa Sukari Stage'),
    ('20L Water Jerrycan + Dispenser Pump', 'Hostel & Furniture', 'goods', 'for_sale', 'fresher_essentials', 650, 'good', 'Gate B, Juja'),
    ('Engineering Drawing Board A2 + T-Square', 'Textbooks & Notes', 'goods', 'for_sale', 'fresher_essentials', 2200, 'good', 'NTTI Workshop Block'),
    ('Lab Coat (Size M, White Cotton)', 'Clothing & Shoes', 'goods', 'for_sale', 'fresher_essentials', 900, 'like_new', 'Chiromo Campus'),
    ('1.8L Electric Kettle (Stainless Steel)', 'Kitchen & Appliances', 'goods', 'for_sale', 'fresher_essentials', 1100, 'good', 'Nyayo Hostel'),
    ('Plastic Study Chair & Foldable Desk', 'Hostel & Furniture', 'goods', 'for_sale', 'fresher_essentials', 2800, 'good', 'Kesses Shopping Centre'),
    ('First-Year Calculus & Linear Algebra Bundle', 'Textbooks & Notes', 'goods', 'for_sale', 'fresher_essentials', 1200, 'good', 'Main Library Steps'),
    ('20L Bucket, Basin & Mop Starter Set', 'Hostel & Furniture', 'goods', 'for_sale', 'fresher_essentials', 700, 'new', 'Eldoret Poly Gate'),
    ('Heavyweight Fleece Blanket (4x6)', 'Hostel & Furniture', 'goods', 'for_sale', 'fresher_essentials', 1300, 'like_new', 'Ruiru Bypass Stage'),
    ('Looking for Affordable Study Lamp', 'Hostel & Furniture', 'goods', 'wanted', 'fresher_essentials', 600, 'fair', 'Lower Kabete'),
    ('Freshers Hostel Orientation & Room Setup Help', 'Laundry & Errands', 'service', 'for_sale', 'fresher_essentials', 500, '', 'Main Campus Quad'),
    ('Stethoscope Littmann Classic II (KMTC)', 'Textbooks & Notes', 'goods', 'for_sale', 'fresher_essentials', 6500, 'like_new', 'KMTC Nairobi Gate'),
    # Mid-Stay (15)
    ('HP EliteBook 840 G5 (Core i5, 8GB, 256GB SSD)', 'Electronics & Laptops', 'goods', 'for_sale', 'mid_stay', 26500, 'good', 'Main Gate, Juja'),
    ('Mountain Bike 26-inch (21 Speed)', 'Bicycles & Gear', 'goods', 'for_sale', 'mid_stay', 11500, 'good', 'Kahawa Wendani'),
    ('Python & Django Project Tutoring (2 hrs)', 'Tutoring & Academic Help', 'service', 'for_sale', 'mid_stay', 800, '', 'UON Chiromo'),
    ('Swap: 24-inch Monitor for Mechanical Keyboard + Cash', 'Electronics & Laptops', 'goods', 'swap', 'mid_stay', 14000, 'like_new', 'Juja Square'),
    ('Laundry Basket Pickup & Folding (Weekly)', 'Laundry & Errands', 'service', 'for_sale', 'mid_stay', 400, '', 'Kenyatta University KM'),
    ('CPA Section 3 & 4 Past Papers + Notes', 'Textbooks & Notes', 'goods', 'for_sale', 'mid_stay', 950, 'good', 'Main Campus'),
    ('Logitech Wireless Mouse + Laptop Stand', 'Electronics & Laptops', 'goods', 'for_sale', 'mid_stay', 1500, 'like_new', 'South B'),
    ('Swap: Acoustic Guitar for Electric Kettle & Blender', 'Hostel & Furniture', 'goods', 'swap', 'mid_stay', 4500, 'good', 'Stage ya Eldoret'),
    ('2-Burner Table Top Gas Stove + 6kg Cylinder', 'Kitchen & Appliances', 'goods', 'for_sale', 'mid_stay', 4200, 'good', 'Gate C, Juja'),
    ('Data Structures & Algorithms Textbook (Cormen)', 'Textbooks & Notes', 'goods', 'for_sale', 'mid_stay', 1800, 'good', 'Engineering Block'),
    ('Wanted: Second-hand Drawing Tablet (Wacom)', 'Electronics & Laptops', 'goods', 'wanted', 'mid_stay', 4000, 'good', 'Nairobi CBD Campus'),
    ('Statistics & SPSS Data Analysis Help', 'Tutoring & Academic Help', 'service', 'for_sale', 'mid_stay', 1200, '', 'Moi University Main'),
    ('Men Timberland Boots (Size 42)', 'Clothing & Shoes', 'goods', 'for_sale', 'mid_stay', 3500, 'like_new', 'Kahawa Sukari'),
    ('32L Microwave (Working Perfectly)', 'Kitchen & Appliances', 'goods', 'for_sale', 'mid_stay', 5800, 'good', 'Roysambu'),
    ('Campus Errands & Parcel Delivery (Juja-CBD)', 'Laundry & Errands', 'service', 'for_sale', 'mid_stay', 350, '', 'Juja Stage'),
    # Leaving Clearance (15)
    ('Leaving Clearance: 90L Mini Fridge (Von)', 'Kitchen & Appliances', 'goods', 'for_sale', 'leaving_clearance', 12500, 'good', 'Mamlaka Hostel'),
    ('Final-Year Clearance: Wooden Study Desk + Chair', 'Hostel & Furniture', 'goods', 'for_sale', 'leaving_clearance', 4500, 'good', 'Kahawa Wendani'),
    ('Moving Out: 6kg Gas Cylinder + Regulator', 'Kitchen & Appliances', 'goods', 'for_sale', 'leaving_clearance', 2900, 'good', 'Gate A, Juja'),
    ('Graduating Sale: 32-inch Hisense TV', 'Electronics & Laptops', 'goods', 'for_sale', 'leaving_clearance', 11000, 'like_new', 'Kesses'),
    ('Clearance: 4x6 Orthopedic Mattress (Clean)', 'Hostel & Furniture', 'goods', 'for_sale', 'leaving_clearance', 4800, 'like_new', 'Ngara'),
    ('Leaving Hostel: Electric Iron Box + Board', 'Kitchen & Appliances', 'goods', 'for_sale', 'leaving_clearance', 1700, 'good', 'Eldoret Poly'),
    ('Graduating: Complete Civil Engineering Notes', 'Textbooks & Notes', 'goods', 'for_sale', 'leaving_clearance', 1500, 'good', 'Main Campus'),
    ('Clearance: 4-Tier Metal Shoe Rack', 'Hostel & Furniture', 'goods', 'for_sale', 'leaving_clearance', 900, 'good', 'Juja Gate B'),
    ('Moving Out: Sayona 2.1CH Subwoofer', 'Electronics & Laptops', 'goods', 'for_sale', 'leaving_clearance', 3800, 'good', 'KM Stage'),
    ('Clearance: Blender + 6-Piece Mug Set', 'Kitchen & Appliances', 'goods', 'for_sale', 'leaving_clearance', 2100, 'good', 'South C'),
    ('Leaving Campus: Curtain Pair + Rod (Dark Grey)', 'Hostel & Furniture', 'goods', 'for_sale', 'leaving_clearance', 1100, 'like_new', 'Kahawa Sukari'),
    ('Graduating: Formal Blazer (Navy Blue, Size 40)', 'Clothing & Shoes', 'goods', 'for_sale', 'leaving_clearance', 2600, 'like_new', 'Nairobi CBD'),
    ('Clearance: 20L Water Dispenser (Hot & Cold)', 'Kitchen & Appliances', 'goods', 'for_sale', 'leaving_clearance', 5200, 'good', 'Gate D, Juja'),
    ('Moving Out: Wardrobe Cloth Rail (Heavy Duty)', 'Hostel & Furniture', 'goods', 'for_sale', 'leaving_clearance', 1400, 'good', 'Kesses Stage'),
    ('Final-Year Clearance: Scientific Graphics Tablet', 'Electronics & Laptops', 'goods', 'for_sale', 'leaving_clearance', 4900, 'like_new', 'NTTI Gate'),
]


class Command(BaseCommand):
    help = 'Seeds Kenyan institutions, categories, demo users, and 45 realistic student listings.'

    def handle(self, *args, **options):
        institutions = {}
        for name, inst_type, county, town in INSTITUTIONS:
            inst, _ = Institution.objects.get_or_create(
                name=name,
                defaults={
                    'institution_type': inst_type,
                    'county': county,
                    'town': town,
                },
            )
            institutions[name] = inst

        categories = {}
        for name in CATEGORIES:
            cat, _ = Category.objects.get_or_create(name=name)
            categories[name] = cat

        users = []
        for email, first_name, last_name, phone, is_verified, inst_name in DEMO_USERS:
            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    'first_name': first_name,
                    'last_name': last_name,
                    'phone': phone,
                    'is_email_verified': is_verified,
                    'institution': institutions[inst_name],
                },
            )
            if created:
                user.set_password('DemoPass123!')
                user.save(update_fields=['password'])
            users.append(user)

        today = timezone.localdate()
        now = timezone.now()
        created_count = 0

        for idx, item in enumerate(LISTING_TEMPLATES):
            title, cat_name, kind, listing_type, stage, price_kes, condition, pickup_area = item
            seller = users[idx % len(users)]
            inst = seller.institution or institutions['University of Nairobi']
            slug = f'demo-{slugify(title)[:200]}'
            available_until = today + timedelta(days=7 + (idx % 21)) if stage == 'leaving_clearance' else None
            featured_until = now + timedelta(days=5) if idx < 3 else None

            listing, created = Listing.objects.get_or_create(
                slug=slug,
                defaults={
                    'seller': seller,
                    'institution': inst,
                    'category': categories[cat_name],
                    'title': title,
                    'description': (
                        f'{title} available around {pickup_area} ({inst.name}). '
                        'Well-kept student item; reach out via ComradeSoko to arrange pickup.'
                    ),
                    'kind': kind,
                    'listing_type': listing_type,
                    'lifecycle_stage': stage,
                    'available_until': available_until,
                    'price_kes': price_kes,
                    'negotiable': idx % 3 != 0,
                    'condition': condition,
                    'pickup_area': pickup_area,
                    'status': Listing.Status.ACTIVE,
                    'featured_until': featured_until,
                },
            )
            image_url = CATEGORY_IMAGE_URLS.get(cat_name, DEMO_IMAGE_URL)
            if created:
                created_count += 1
                ListingImage.objects.create(
                    listing=listing,
                    image_url=image_url,
                    is_primary=True,
                )
            elif image_url != DEMO_IMAGE_URL:
                # Backfill existing demo listings still using the generic placeholder.
                ListingImage.objects.filter(
                    listing=listing,
                    image_url=DEMO_IMAGE_URL,
                ).update(image_url=image_url)

        self.stdout.write(
            self.style.SUCCESS(
                f'Seeded {len(institutions)} institutions, {len(categories)} categories, '
                f'{len(users)} demo users, and {created_count} new listings '
                f'(total listings: {Listing.objects.count()}).'
            )
        )
