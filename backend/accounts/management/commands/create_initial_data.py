from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from decimal import Decimal
from accounts.models import Role, Brand
from allocations.models import Warehouse, SKU, SKUBatch

User = get_user_model()


class Command(BaseCommand):
    help = 'Create initial seed data'

    def handle(self, *args, **options):
        self.stdout.write('Creating initial data...')

        brands_data = [
            {'name': '品牌A', 'code': 'BRAND_A'},
            {'name': '品牌B', 'code': 'BRAND_B'},
            {'name': '品牌C', 'code': 'BRAND_C'},
        ]
        brands = {}
        for bd in brands_data:
            brand, created = Brand.objects.get_or_create(code=bd['code'], defaults=bd)
            brands[bd['code']] = brand
            if created:
                self.stdout.write(f'  Created brand: {brand.name}')

        warehouses_data = [
            {'name': '央厨A仓', 'code': 'WH_A', 'address': '上海市浦东新区央厨路1号', 'is_central': True},
            {'name': '品牌B仓', 'code': 'WH_B', 'address': '北京市朝阳区冷链园B栋', 'is_central': False},
            {'name': '品牌C仓', 'code': 'WH_C', 'address': '广州市天河区冷链中心C区', 'is_central': False},
        ]
        warehouses = {}
        for wd in warehouses_data:
            wh, created = Warehouse.objects.get_or_create(code=wd['code'], defaults=wd)
            warehouses[wd['code']] = wh
            if created:
                self.stdout.write(f'  Created warehouse: {wh.name}')

        sku_data = [
            {'name': '鸡腿排', 'code': 'SKU_CHICKEN_001', 'unit': 'kg', 'specification': '10kg/箱'},
            {'name': '鸡胸肉', 'code': 'SKU_CHICKEN_002', 'unit': 'kg', 'specification': '10kg/箱'},
        ]
        skus = {}
        for sd in sku_data:
            sku, created = SKU.objects.get_or_create(code=sd['code'], defaults=sd)
            skus[sd['code']] = sku
            if created:
                self.stdout.write(f'  Created SKU: {sku.name}')

        today = timezone.now().date()
        batches_data = [
            {'sku_code': 'SKU_CHICKEN_001', 'batch_no': 'BATCH20260613001', 'warehouse_code': 'WH_A', 'production_date': today, 'expiry_date': today + timezone.timedelta(days=180), 'quantity': Decimal('5000.00')},
            {'sku_code': 'SKU_CHICKEN_001', 'batch_no': 'BATCH20260613002', 'warehouse_code': 'WH_B', 'production_date': today, 'expiry_date': today + timezone.timedelta(days=180), 'quantity': Decimal('0.00')},
            {'sku_code': 'SKU_CHICKEN_001', 'batch_no': 'BATCH20260613003', 'warehouse_code': 'WH_C', 'production_date': today, 'expiry_date': today + timezone.timedelta(days=180), 'quantity': Decimal('100.00')},
        ]
        for bd in batches_data:
            sku = skus[bd['sku_code']]
            warehouse = warehouses[bd['warehouse_code']]
            _, created = SKUBatch.objects.get_or_create(
                sku=sku, batch_no=bd['batch_no'], warehouse=warehouse,
                defaults={
                    'production_date': bd['production_date'],
                    'expiry_date': bd['expiry_date'],
                    'quantity': bd['quantity'],
                }
            )
            if created:
                self.stdout.write(f'  Created batch: {bd["batch_no"]} @ {warehouse.name}')

        users_data = [
            {'username': 'admin', 'password': 'admin123', 'role': Role.CENTRAL_KITCHEN, 'email': 'admin@coldchain.local', 'is_superuser': True, 'is_staff': True},
            {'username': 'planner', 'password': 'planner123', 'role': Role.CENTRAL_KITCHEN, 'email': 'planner@coldchain.local'},
            {'username': 'brand_a_buyer', 'password': 'buyer123', 'role': Role.BRAND_PURCHASER, 'email': 'buyer_a@coldchain.local', 'brand_code': 'BRAND_A'},
            {'username': 'brand_b_buyer', 'password': 'buyer123', 'role': Role.BRAND_PURCHASER, 'email': 'buyer_b@coldchain.local', 'brand_code': 'BRAND_B'},
            {'username': 'logistics', 'password': 'logistics123', 'role': Role.LOGISTICS, 'email': 'logistics@coldchain.local'},
            {'username': 'finance', 'password': 'finance123', 'role': Role.FINANCE, 'email': 'finance@coldchain.local'},
        ]
        for ud in users_data:
            if not User.objects.filter(username=ud['username']).exists():
                user = User.objects.create_user(
                    username=ud['username'],
                    password=ud['password'],
                    email=ud.get('email', ''),
                    role=ud['role'],
                    is_superuser=ud.get('is_superuser', False),
                    is_staff=ud.get('is_staff', False),
                )
                if 'brand_code' in ud and ud['brand_code'] in brands:
                    user.brand = brands[ud['brand_code']]
                    user.save()
                self.stdout.write(f'  Created user: {user.username} / {ud["password"]}')

        self.stdout.write(self.style.SUCCESS('Initial data creation complete!'))
