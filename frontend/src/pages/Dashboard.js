import React, { useState, useEffect } from 'react'
import { Row, Col, Card, Statistic, Table, Tag, Space } from 'antd'
import {
  InboxOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  CarOutlined,
  WarningOutlined,
} from '@ant-design/icons'
import { allocationAPI } from '../services/api'
import dayjs from 'dayjs'

const STATUS_COLORS = {
  draft: 'default',
  pending_brand: 'processing',
  pending_outbound: 'warning',
  in_transit: 'blue',
  delivered: 'success',
  rejected: 'error',
}

const STATUS_LABELS = {
  draft: '草稿',
  pending_brand: '待品牌确认',
  pending_outbound: '待出库',
  in_transit: '在途',
  delivered: '已签收',
  rejected: '驳回',
}

function Dashboard() {
  const [stats, setStats] = useState({
    total: 0,
    draft: 0,
    pending_brand: 0,
    pending_outbound: 0,
    in_transit: 0,
    delivered: 0,
    rejected: 0,
  })
  const [recentOrders, setRecentOrders] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchData()
  }, [])

  const fetchData = async () => {
    try {
      const response = await allocationAPI.list({ page_size: 100 })
      const orders = response.data.results || response.data
      
      const newStats = {
        total: orders.length,
        draft: orders.filter(o => o.status === 'draft').length,
        pending_brand: orders.filter(o => o.status === 'pending_brand').length,
        pending_outbound: orders.filter(o => o.status === 'pending_outbound').length,
        in_transit: orders.filter(o => o.status === 'in_transit').length,
        delivered: orders.filter(o => o.status === 'delivered').length,
        rejected: orders.filter(o => o.status === 'rejected').length,
      }
      setStats(newStats)
      setRecentOrders(orders.slice(0, 10))
    } catch (error) {
      console.error('获取数据失败:', error)
    } finally {
      setLoading(false)
    }
  }

  const columns = [
    {
      title: '调拨单号',
      dataIndex: 'order_no',
      key: 'order_no',
      render: (text) => <a>{text}</a>,
    },
    {
      title: '标题',
      dataIndex: 'title',
      key: 'title',
    },
    {
      title: '品牌',
      dataIndex: 'brand_name',
      key: 'brand_name',
    },
    {
      title: '调出仓库',
      dataIndex: 'from_warehouse_name',
      key: 'from_warehouse_name',
    },
    {
      title: '调入仓库',
      dataIndex: 'to_warehouse_name',
      key: 'to_warehouse_name',
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status) => (
        <Tag color={STATUS_COLORS[status]}>{STATUS_LABELS[status]}</Tag>
      ),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (time) => dayjs(time).format('YYYY-MM-DD HH:mm'),
    },
  ]

  return (
    <div>
      <h2 style={{ marginBottom: 24 }}>仪表盘</h2>
      
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col span={4}>
          <Card>
            <Statistic
              title="全部调拨单"
              value={stats.total}
              prefix={<InboxOutlined />}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card>
            <Statistic
              title="草稿"
              value={stats.draft}
              prefix={<ClockCircleOutlined />}
              valueStyle={{ color: '#666' }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card>
            <Statistic
              title="待品牌确认"
              value={stats.pending_brand}
              prefix={<ClockCircleOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card>
            <Statistic
              title="待出库"
              value={stats.pending_outbound}
              prefix={<WarningOutlined />}
              valueStyle={{ color: '#faad14' }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card>
            <Statistic
              title="在途"
              value={stats.in_transit}
              prefix={<CarOutlined />}
              valueStyle={{ color: '#13c2c2' }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card>
            <Statistic
              title="已签收"
              value={stats.delivered}
              prefix={<CheckCircleOutlined />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
      </Row>

      <Card title="最近调拨单" variant="outlined">
        <Table
          columns={columns}
          dataSource={recentOrders}
          rowKey="id"
          loading={loading}
          pagination={false}
        />
      </Card>
    </div>
  )
}

export default Dashboard
