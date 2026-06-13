from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('allocations', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='GPSTrackPoint',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('latitude', models.DecimalField(decimal_places=6, max_digits=10, verbose_name='纬度')),
                ('longitude', models.DecimalField(decimal_places=6, max_digits=10, verbose_name='经度')),
                ('timestamp', models.DateTimeField(auto_now_add=True, verbose_name='时间戳')),
                ('speed', models.FloatField(blank=True, null=True, verbose_name='速度(km/h)')),
                ('temperature', models.FloatField(blank=True, null=True, verbose_name='温度(°C)')),
                ('remark', models.CharField(blank=True, max_length=255, verbose_name='备注')),
                ('allocation', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='gps_points', to='allocations.allocationorder', verbose_name='调拨单')),
            ],
            options={
                'verbose_name': 'GPS轨迹点',
                'verbose_name_plural': 'GPS轨迹点',
                'ordering': ['-timestamp'],
            },
        ),
    ]
