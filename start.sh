#!/bin/bash
echo "========================================"
echo " 冷链央厨调拨系统 - 一键启动"
echo "========================================"
echo ""

echo "[1/3] 停止并清理旧容器..."
docker-compose down -v

echo ""
echo "[2/3] 构建并启动所有服务..."
docker-compose up -d --build

echo ""
echo "[3/3] 等待服务启动完成..."
echo "正在等待 PostgreSQL 就绪..."
sleep 10

echo "正在运行数据库迁移和初始化数据..."
docker-compose exec -T backend python manage.py wait_for_db
docker-compose exec -T backend python manage.py migrate
docker-compose exec -T backend python manage.py create_initial_data

echo ""
echo "========================================"
echo " 系统启动完成！"
echo "========================================"
echo ""
echo "访问地址："
echo "  - 前端应用:      http://localhost:3000"
echo "  - 后端API:       http://localhost:8000"
echo "  - Swagger文档:   http://localhost:8000/swagger/"
echo "  - Redoc文档:     http://localhost:8000/redoc/"
echo "  - RabbitMQ管理:  http://localhost:15672 (guest/guest)"
echo "  - MinIO控制台:   http://localhost:9001 (minioadmin/minioadmin123)"
echo "  - Mailhog邮件:   http://localhost:8025"
echo ""
echo "测试账号："
echo "  - 央厨计划: planner / planner123"
echo "  - 品牌采购: brand_b_buyer / buyer123"
echo "  - 冷链物流: logistics / logistics123"
echo "  - 财务:     finance / finance123"
echo ""
echo "查看日志: docker-compose logs -f"
echo "停止服务: docker-compose down"
echo "========================================"
