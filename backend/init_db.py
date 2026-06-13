#!/usr/bin/env python3
"""
数据库初始化与迁移脚本
用于冷链央厨调拨系统的数据库设置
"""

import os
import sys
import django

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'coldchain.settings')
django.setup()

from django.core.management import execute_from_command_line
from django.db import connection
from accounts.models import User, Brand, Role
from allocations.models import Warehouse, SKU, SKUBatch
from datetime import date, timedelta
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_tables():
    """创建所有数据表"""
    logger.info("正在创建数据表...")
    execute_from_command_line(['manage.py', 'migrate', '--noinput'])
    logger.info("✓ 数据表创建完成")


def create_initial_data():
    """创建初始数据"""
    logger.info("正在创建初始数据...")

    brands_data = [
        {'name': '品牌A', 'code': 'BRAND_A'},
        {'name': '品牌B', 'code': 'BRAND_B'},
        {'name': '品牌C', 'code': 'BRAND_C'},
    ]
    for brand_data in brands_data:
        Brand.objects.get_or_create(code=brand_data['code'], defaults=brand_data)

    warehouses_data = [
        {'name': '央厨仓库', 'code': 'WH_CENTRAL', 'address': '上海市嘉定区某路1号', 'is_central': True},
        {'name': '品牌A仓库', 'code': 'WH_BRAND_A', 'address': '上海市浦东新区某路2号', 'is_central': False},
        {'name': '品牌B仓库', 'code': 'WH_BRAND_B', 'address': '上海市闵行区某路3号', 'is_central': False},
        {'name': '品牌C仓库', 'code': 'WH_BRAND_C', 'address': '上海市松江区某路4号', 'is_central': False},
    ]
    for wh_data in warehouses_data:
        Warehouse.objects.get_or_create(code=wh_data['code'], defaults=wh_data)

    central_wh = Warehouse.objects.get(code='WH_CENTRAL')

    sku_data = [
        {'name': '鸡腿排（冷冻）', 'code': 'SKU_CHICKEN_LEG_001', 'unit': 'kg', 'specification': '500g/盒'},
        {'name': '鸡腿排（冷藏）', 'code': 'SKU_CHICKEN_LEG_002', 'unit': 'kg', 'specification': '500g/盒'},
        {'name': '鸡胸肉（冷冻）', 'code': 'SKU_CHICKEN_BREAST_001', 'unit': 'kg', 'specification': '1kg/袋'},
    ]
    for sku_item in sku_data:
        SKU.objects.get_or_create(code=sku_item['code'], defaults=sku_item)

    chicken_sku = SKU.objects.get(code='SKU_CHICKEN_LEG_001')
    today = date.today()

    batch_data = [
        {
            'sku': chicken_sku,
            'batch_no': f'BATCH_{today.strftime("%Y%m%d")}_001',
            'production_date': today - timedelta(days=5),
            'expiry_date': today + timedelta(days=25),
            'warehouse': central_wh,
            'quantity': 1000.00,
        },
        {
            'sku': chicken_sku,
            'batch_no': f'BATCH_{today.strftime("%Y%m%d")}_002',
            'production_date': today - timedelta(days=3),
            'expiry_date': today + timedelta(days=27),
            'warehouse': central_wh,
            'quantity': 800.00,
        },
    ]
    for batch_item in batch_data:
        SKUBatch.objects.get_or_create(
            batch_no=batch_item['batch_no'],
            defaults=batch_item
        )

    users_data = [
        {
            'username': 'planner',
            'email': 'planner@coldchain.local',
            'role': Role.CENTRAL_KITCHEN,
            'password': 'planner123',
            'first_name': '央厨',
            'last_name': '计划员',
        },
        {
            'username': 'brand_a_buyer',
            'email': 'buyer_a@coldchain.local',
            'role': Role.BRAND_PURCHASER,
            'brand_code': 'BRAND_A',
            'password': 'buyer123',
            'first_name': '品牌A',
            'last_name': '采购员',
        },
        {
            'username': 'brand_b_buyer',
            'email': 'buyer_b@coldchain.local',
            'role': Role.BRAND_PURCHASER,
            'brand_code': 'BRAND_B',
            'password': 'buyer123',
            'first_name': '品牌B',
            'last_name': '采购员',
        },
        {
            'username': 'brand_c_buyer',
            'email': 'buyer_c@coldchain.local',
            'role': Role.BRAND_PURCHASER,
            'brand_code': 'BRAND_C',
            'password': 'buyer123',
            'first_name': '品牌C',
            'last_name': '采购员',
        },
        {
            'username': 'logistics_1',
            'email': 'logistics@coldchain.local',
            'role': Role.LOGISTICS,
            'password': 'logistics123',
            'first_name': '冷链',
            'last_name': '物流员',
        },
        {
            'username': 'finance_1',
            'email': 'finance@coldchain.local',
            'role': Role.FINANCE,
            'password': 'finance123',
            'first_name': '财务',
            'last_name': '专员',
        },
    ]

    for user_data in users_data:
        brand_code = user_data.pop('brand_code', None)
        if not User.objects.filter(username=user_data['username']).exists():
            user = User.objects.create_user(
                **user_data
            )
            if brand_code:
                user.brand = Brand.objects.get(code=brand_code)
                user.save()
            logger.info(f"✓ 创建用户: {user.username} ({user.get_role_display()})")

    logger.info("✓ 初始数据创建完成")


def init_database():
    """初始化数据库"""
    logger.info("=" * 70)
    logger.info("  冷链央厨调拨系统 - 数据库初始化")
    logger.info("=" * 70)
    logger.info()

    try:
        create_tables()
        create_initial_data()

        logger.info()
        logger.info("=" * 70)
        logger.info("  ✓ 数据库初始化完成")
        logger.info("=" * 70)
        logger.info()
        logger.info("测试账户:")
        logger.info("  - 央厨计划员: planner / planner123")
        logger.info("  - 品牌A采购: brand_a_buyer / buyer123")
        logger.info("  - 品牌B采购: brand_b_buyer / buyer123")
        logger.info("  - 冷链物流: logistics_1 / logistics123")
        logger.info("  - 财务专员: finance_1 / finance123")
        logger.info()

    except Exception as e:
        logger.error(f"✗ 数据库初始化失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    init_database()
