from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('accounts', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Warehouse',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, verbose_name='仓库名称')),
                ('code', models.CharField(max_length=50, unique=True, verbose_name='仓库编码')),
                ('address', models.CharField(blank=True, max_length=255, verbose_name='地址')),
                ('is_central', models.BooleanField(default=False, verbose_name='是否央厨仓')),
            ],
            options={
                'verbose_name': '仓库',
                'verbose_name_plural': '仓库',
            },
        ),
        migrations.CreateModel(
            name='SKU',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, verbose_name='商品名称')),
                ('code', models.CharField(max_length=50, unique=True, verbose_name='SKU编码')),
                ('unit', models.CharField(default='kg', max_length=20, verbose_name='单位')),
                ('specification', models.CharField(blank=True, max_length=100, verbose_name='规格')),
            ],
            options={
                'verbose_name': 'SKU',
                'verbose_name_plural': 'SKU',
            },
        ),
        migrations.CreateModel(
            name='SKUBatch',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('batch_no', models.CharField(max_length=100, verbose_name='批次号')),
                ('production_date', models.DateField(verbose_name='生产日期')),
                ('expiry_date', models.DateField(verbose_name='保质期至')),
                ('quantity', models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='库存数量')),
                ('sku', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='batches', to='allocations.sku', verbose_name='SKU')),
                ('warehouse', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='batches', to='allocations.warehouse', verbose_name='仓库')),
            ],
            options={
                'verbose_name': 'SKU批次',
                'verbose_name_plural': 'SKU批次',
                'unique_together': {('sku', 'batch_no', 'warehouse')},
            },
        ),
        migrations.CreateModel(
            name='AllocationOrder',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('order_no', models.CharField(max_length=50, unique=True, verbose_name='调拨单号')),
                ('title', models.CharField(max_length=200, verbose_name='标题')),
                ('status', models.CharField(choices=[('draft', '草稿'), ('pending_brand', '待品牌确认'), ('pending_outbound', '待出库'), ('in_transit', '在途'), ('delivered', '已签收'), ('rejected', '驳回')], default='draft', max_length=20, verbose_name='状态')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='创建时间')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='更新时间')),
                ('version', models.IntegerField(default=1, verbose_name='版本号')),
                ('remark', models.TextField(blank=True, verbose_name='备注')),
                ('brand_confirm_at', models.DateTimeField(blank=True, null=True, verbose_name='品牌确认时间')),
                ('outbound_at', models.DateTimeField(blank=True, null=True, verbose_name='出库时间')),
                ('delivered_at', models.DateTimeField(blank=True, null=True, verbose_name='签收时间')),
                ('reject_reason', models.TextField(blank=True, verbose_name='驳回原因')),
                ('rejected_at', models.DateTimeField(blank=True, null=True, verbose_name='驳回时间')),
                ('last_gps_update', models.DateTimeField(blank=True, null=True, verbose_name='最后GPS更新时间')),
                ('brand', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='allocations', to='accounts.brand', verbose_name='品牌')),
                ('brand_confirm_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='confirmed_allocations', to='accounts.user', verbose_name='品牌确认人')),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='created_allocations', to='accounts.user', verbose_name='创建人')),
                ('delivered_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='delivered_allocations', to='accounts.user', verbose_name='签收人')),
                ('from_warehouse', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='out_allocations', to='allocations.warehouse', verbose_name='调出仓库')),
                ('outbound_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='outbound_allocations', to='accounts.user', verbose_name='出库人')),
                ('rejected_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='rejected_allocations', to='accounts.user', verbose_name='驳回人')),
                ('to_warehouse', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='in_allocations', to='allocations.warehouse', verbose_name='调入仓库')),
            ],
            options={
                'verbose_name': '调拨单',
                'verbose_name_plural': '调拨单',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='AllocationItem',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('quantity', models.DecimalField(decimal_places=2, max_digits=12, verbose_name='调拨数量')),
                ('unit_price', models.DecimalField(decimal_places=2, default=0, max_digits=10, verbose_name='单价')),
                ('allocation', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='items', to='allocations.allocationorder', verbose_name='调拨单')),
                ('sku', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='allocation_items', to='allocations.sku', verbose_name='SKU')),
                ('sku_batch', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='allocation_items', to='allocations.skubatch', verbose_name='批次')),
            ],
            options={
                'verbose_name': '调拨明细',
                'verbose_name_plural': '调拨明细',
            },
        ),
    ]
