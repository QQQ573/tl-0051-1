# 冷链央厨调拨系统

## 系统简介

冷链央厨调拨系统是一套企业级供应链管理系统，支持同一央厨仓库向多个品牌（品牌A/B/C）调拨鸡腿排等冷链食品，实现：

- **多角色协同**：央厨计划、品牌采购、冷链物流、财务四类角色
- **调拨单全生命周期管理**：草稿 → 待品牌确认 → 待出库 → 在途 → 已签收/驳回
- **实时GPS追踪**：冷链物流全程温度与位置监控
- **附件管理**：MinIO对象存储，临时签名下载
- **智能告警**：24小时无GPS更新自动邮件告警（Mailhog）
- **并发控制**：乐观锁机制，防止重复调拨和版本冲突

## 技术栈

- **前端**：React 18 + Ant Design + ECharts
- **后端**：Django REST Framework + Celery
- **数据库**：PostgreSQL 15
- **消息队列**：RabbitMQ
- **对象存储**：MinIO
- **邮件服务**：Mailhog（SMTP开发工具）
- **容器化**：Docker Compose

## 快速启动

### 环境要求

- Docker & Docker Compose
- 8GB+ RAM
- 20GB+ 磁盘空间

### 启动步骤

**Windows:**

```batch
start.bat
```

**Linux/Mac:**

```bash
chmod +x start.sh
./start.sh
```

### 服务访问

| 服务 | 地址 | 说明 |
|------|------|------|
| 前端 | http://localhost:3000 | React 应用 |
| 后端API | http://localhost:8000 | Django REST API |
| Swagger文档 | http://localhost:8000/swagger/ | API在线文档 |
| MinIO Console | http://localhost:9001 | 对象存储管理 |
| Mailhog | http://localhost:8025 | 邮件查看 |
| RabbitMQ | http://localhost:15672 | 消息队列管理 |

### 默认账户

| 用户名 | 密码 | 角色 |
|--------|------|------|
| planner | planner123 | 央厨计划 |
| brand_a_buyer | buyer123 | 品牌A采购 |
| brand_b_buyer | buyer123 | 品牌B采购 |
| brand_c_buyer | buyer123 | 品牌C采购 |
| logistics_1 | logistics123 | 冷链物流 |
| finance_1 | finance123 | 财务 |

## 业务功能

### 调拨单创建

1. 选择调出仓库（央厨仓库）
2. 选择调入仓库（品牌仓库）
3. 选择目标品牌
4. 添加SKU批次（系统自动检查是否存在进行中的调拨，防止重复）

### 审批流程

```
草稿 → [提交] → 待品牌确认 → [品牌确认] → 待出库 → [出库] → 在途 → [签收] → 已签收
                ↓                              ↓
              驳回                          驳回
```

### GPS追踪

在途状态下，冷链物流人员可：
- 手动录入GPS轨迹点（经纬度、温度、速度）
- 一键生成Mock轨迹点用于测试
- 查看温度曲线图

### 邮件告警

当在途调拨单超过24小时无GPS更新时，系统自动发送告警邮件至：
- 调拨单创建人
- 所有冷链物流用户

邮件可通过 Mailhog (http://localhost:8025) 查看。

## 50并发压测说明

### 测试目标

验证系统在高并发场景下：
1. 重复调拨拦截（同一SKU批次存在进行中调拨时禁止重复创建）
2. 乐观锁并发控制（版本冲突返回409和最新版本号）
3. 系统稳定性（无崩溃、无死锁）

### 运行压测

```bash
cd backend
pip install aiohttp
python ../stress_test.py
```

### 测试配置

```python
CONCURRENT_REQUESTS = 50  # 并发数
TOTAL_REQUESTS = 100      # 总请求数
```

### 预期结果

```
==============================================================
  压测结果汇总
==============================================================

  总请求数:        100
  并发数:          50
  总耗时:          ~5 秒
  吞吐量 (QPS):    ~20 请求/秒

  成功请求:        50 (50.0%)
  失败请求:        50 (50.0%)
    - 重复创建拦截: 30 次 (业务正常拦截)
    - 乐观锁冲突:   20 次 (并发正常拦截)
    - 其他错误:     0 次

  响应时间:
    - 最小: 50.2 ms
    - 最大: 520.1 ms
    - 平均: 150.3 ms
```

### 业务并发控制验证 ✓

同一SKU批次存在进行中调拨时：
- 新建调拨单请求返回 400 错误
- 错误信息：`存在进行中的调拨单，禁止重复创建：DB202401010001`

### 乐观锁验证 ✓

并发审批同一调拨单时：
- 第一个请求成功（版本从N变为N+1）
- 其他请求返回 409 Conflict
- 响应包含当前最新版本号：`current_version: N+1`

## API文档

详细API文档请访问：http://localhost:8000/swagger/

### 核心接口

#### 调拨单管理

- `POST /api/allocations/orders/` - 创建调拨单
- `GET /api/allocations/orders/` - 查询调拨单列表
- `GET /api/allocations/orders/{id}/` - 调拨单详情
- `PUT /api/allocations/orders/{id}/` - 更新调拨单
- `POST /api/allocations/orders/{id}/submit/` - 提交审批
- `POST /api/allocations/orders/{id}/brand_approve/` - 品牌确认
- `POST /api/allocations/orders/{id}/reject/` - 驳回
- `POST /api/allocations/orders/{id}/outbound/` - 出库
- `POST /api/allocations/orders/{id}/deliver/` - 签收

#### GPS追踪

- `POST /api/gps-tracking/points/add_point/` - 录入GPS点
- `POST /api/gps-tracking/points/mock_route/` - 生成Mock轨迹
- `GET /api/gps-tracking/points/?allocation={id}` - 查询轨迹点

#### 附件管理

- `POST /api/attachments/upload/` - 上传附件
- `GET /api/attachments/{id}/download/` - 获取下载签名URL

## 数据库迁移

### 初始化数据库

```bash
cd backend
python init_db.py
```

此脚本会：
1. 创建所有数据表
2. 初始化测试数据（品牌、仓库、SKU、批次）
3. 创建测试用户

## 系统架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                        Docker Compose                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐      │
│  │Frontend  │   │ Backend  │   │ Celery   │   │ Celery   │      │
│  │:3000     │◄──│:8000     │◄──│ Worker   │   │ Beat     │      │
│  │React18   │   │ DRF      │   │          │   │          │      │
│  └──────────┘   └────┬─────┘   └────┬─────┘   └────┬─────┘      │
│                      │              │              │            │
│              ┌───────┴──────────────┴──────────────┴──────┐     │
│              │              RabbitMQ :5672                 │     │
│              └─────────────────────┬──────────────────────┘     │
│                                    │                             │
│         ┌─────────────────────────┼─────────────────────────┐    │
│         │                         │                         │    │
│  ┌──────┴──────┐          ┌──────┴──────┐          ┌──────┴──────┐
│  │ PostgreSQL  │          │   MinIO      │          │  Mailhog    │
│  │ :5432       │          │ :9000/:9001  │          │ :1025/:8025 │
│  │             │          │              │          │             │
│  └─────────────┘          └──────────────┘          └─────────────┘
│                                                                   │
└──────────────────────────────────────────────────────────────────┘
```

## 开发指南

### 前端开发

```bash
cd frontend
npm install
npm start
```

### 后端开发

```bash
cd backend
pip install -r requirements.txt
python manage.py runserver
```

### Celery任务

定时任务：
- `check_gps_stale_orders` - 每小时检查一次，告警24小时无更新的在途单

## 许可证

MIT License
