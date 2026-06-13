from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from drf_yasg.views import get_schema_view
from drf_yasg.generators import SchemaGenerator
from drf_yasg import openapi

router = DefaultRouter()

api_info = openapi.Info(
    title='冷链央厨调拨系统 API',
    default_version='v1',
    description='''## 系统概述

冷链央厨调拨系统 API 文档，提供调拨单全生命周期管理功能。

## 核心功能

- **调拨单管理**：创建、审批、状态流转
- **GPS追踪**：实时轨迹点录入与查询
- **附件管理**：MinIO云存储，临时签名下载
- **邮件告警**：24小时无GPS更新自动告警

## 用户角色

- `central_kitchen`: 央厨计划（创建调拨单、出库）
- `brand_purchaser`: 品牌采购（确认调拨、驳回）
- `logistics`: 冷链物流（GPS录入、签收）
- `finance`: 财务（查看）

## 认证方式

API 使用 Token 认证，登录后获取 Token，在请求头中添加：

```
Authorization: Token <your-token-here>
```

## 调拨单状态流转

```
草稿(DRAFT) → 待品牌确认(PENDING_BRAND) → 待出库(PENDING_OUTBOUND) → 在途(IN_TRANSIT) → 已签收(DELIVERED)
                ↓                        ↓
              驳回(REJECTED)          驳回(REJECTED)
```

## 并发控制

采用乐观锁机制，所有状态变更操作需要携带当前 `version` 字段。
版本冲突时返回 HTTP 409，包含当前最新版本号。

## Mock GPS轨迹

在途状态可调用 `/api/gps-tracking/points/mock_route/` 生成模拟轨迹点，便于测试。

---
**API Base URL**: `/api/`
''',
    contact=openapi.Contact(email='support@coldchain.local'),
    license=openapi.License(name='MIT License'),
)

schema_view = get_schema_view(
    api_info,
    generator_class=SchemaGenerator,
    public=True,
    permission_classes=[AllowAny],
)


@api_view(['GET'])
@permission_classes([AllowAny])
def api_root(request):
    return Response({
        'message': '冷链央厨调拨系统 API',
        'version': 'v1',
        'documentation': '/swagger/',
        'redoc': '/redoc/',
        'endpoints': {
            'accounts': '/api/accounts/',
            'allocations': '/api/allocations/',
            'gps_tracking': '/api/gps-tracking/',
            'attachments': '/api/attachments/',
        }
    })


urlpatterns = [
    path('', api_root, name='api-root'),
    path('swagger<format>/', schema_view.without_ui(cache_timeout=0), name='schema-json'),
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
    path('api/', include(router.urls)),
    path('api/accounts/', include('accounts.urls')),
    path('api/allocations/', include('allocations.urls')),
    path('api/gps-tracking/', include('gps_tracking.urls')),
    path('api/attachments/', include('attachments.urls')),
]
