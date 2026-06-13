import React, { useState, useEffect } from 'react'
import { Table, Button, Space, Tag, Select, Input, Form, Modal, message } from 'antd'
import { PlusOutlined, EyeOutlined, EditOutlined } from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'
import { allocationAPI, masterDataAPI } from '../services/api'
import { useAuth } from '../context/AuthContext'
import dayjs from 'dayjs'

const { Option } = Select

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

function AllocationList() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const [orders, setOrders] = useState([])
  const [loading, setLoading] = useState(true)
  const [brands, setBrands] = useState([])
  const [warehouses, setWarehouses] = useState([])
  const [filters, setFilters] = useState({})
  const [rejectModalVisible, setRejectModalVisible] = useState(false)
  const [selectedOrder, setSelectedOrder] = useState(null)
  const [rejectForm] = Form.useForm()

  useEffect(() => {
    fetchMasterData()
    fetchOrders()
  }, [filters])

  const fetchMasterData = async () => {
    try {
      const [brandsRes, warehousesRes] = await Promise.all([
        masterDataAPI.getBrands(),
        masterDataAPI.getWarehouses(),
      ])
      setBrands(brandsRes.data.results || brandsRes.data)
      setWarehouses(warehousesRes.data.results || warehousesRes.data)
    } catch (error) {
      console.error('获取基础数据失败:', error)
    }
  }

  const fetchOrders = async () => {
    setLoading(true)
    try {
      const response = await allocationAPI.list(filters)
      setOrders(response.data.results || response.data)
    } catch (error) {
      message.error('获取调拨单列表失败')
    } finally {
      setLoading(false)
    }
  }

  const handleAction = async (action, order, extraData = {}) => {
    try {
      const actions = {
        submit: allocationAPI.submit,
        brand_approve: allocationAPI.brandApprove,
        reject: allocationAPI.reject,
        outbound: allocationAPI.outbound,
        deliver: allocationAPI.deliver,
      }
      
      await actions[action](order.id, { version: order.version, ...extraData })
      message.success('操作成功')
      fetchOrders()
    } catch (error) {
      if (error.response?.status === 409) {
        message.error(`并发冲突，当前版本: ${error.response.data.current_version}，请刷新后重试`)
      } else {
        message.error(error.response?.data?.detail || '操作失败')
      }
    }
  }

  const showRejectModal = (order) => {
    setSelectedOrder(order)
    setRejectModalVisible(true)
  }

  const handleReject = async () => {
    try {
      const values = await rejectForm.validateFields()
      await handleAction('reject', selectedOrder, { reject_reason: values.reason })
      setRejectModalVisible(false)
      rejectForm.resetFields()
    } catch (error) {
      console.error('驳回失败:', error)
    }
  }

  const getActionButtons = (record) => {
    const buttons = []
    buttons.push(
      <Button
        type="link"
        icon={<EyeOutlined />}
        onClick={() => navigate(`/allocations/${record.id}`)}
        key="view"
      >
        查看
      </Button>
    )

    if (record.status === 'draft' && ['central_kitchen', 'brand_purchaser'].includes(user?.role)) {
      buttons.push(
        <Button
          type="link"
          icon={<EditOutlined />}
          onClick={() => navigate(`/allocations/${record.id}`)}
          key="edit"
        >
          编辑
        </Button>
      )
      buttons.push(
        <Button
          type="primary"
          size="small"
          onClick={() => handleAction('submit', record)}
          key="submit"
        >
          提交
        </Button>
      )
    }

    if (record.status === 'pending_brand') {
      if (user?.role === 'brand_purchaser') {
        buttons.push(
          <Button
            type="primary"
            size="small"
            onClick={() => handleAction('brand_approve', record)}
            key="approve"
          >
            确认
          </Button>
        )
      }
      if (['brand_purchaser', 'central_kitchen'].includes(user?.role)) {
        buttons.push(
          <Button
            danger
            size="small"
            onClick={() => showRejectModal(record)}
            key="reject"
          >
            驳回
          </Button>
        )
      }
    }

    if (record.status === 'pending_outbound' && user?.role === 'central_kitchen') {
      buttons.push(
        <Button
          type="primary"
          size="small"
          onClick={() => handleAction('outbound', record)}
          key="outbound"
        >
          出库
        </Button>
      )
      buttons.push(
        <Button
          danger
          size="small"
          onClick={() => showRejectModal(record)}
          key="reject"
        >
          驳回
        </Button>
      )
    }

    if (record.status === 'in_transit' && user?.role === 'logistics') {
      buttons.push(
        <Button
          type="primary"
          size="small"
          onClick={() => handleAction('deliver', record)}
          key="deliver"
        >
          签收
        </Button>
      )
    }

    return <Space>{buttons}</Space>
  }

  const columns = [
    {
      title: '调拨单号',
      dataIndex: 'order_no',
      key: 'order_no',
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
      title: '版本',
      dataIndex: 'version',
      key: 'version',
      width: 80,
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (time) => dayjs(time).format('YYYY-MM-DD HH:mm'),
    },
    {
      title: '操作',
      key: 'actions',
      render: (_, record) => getActionButtons(record),
    },
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16 }}>
        <h2 style={{ margin: 0 }}>调拨单列表</h2>
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => navigate('/allocations/create')}
        >
          创建调拨单
        </Button>
      </div>

      <Card variant="outlined" style={{ marginBottom: 16 }}>
        <Space wrap>
          <Select
            placeholder="状态筛选"
            style={{ width: 150 }}
            allowClear
            onChange={(value) => setFilters({ ...filters, status: value })}
          >
            {Object.entries(STATUS_LABELS).map(([key, label]) => (
              <Option key={key} value={key}>{label}</Option>
            ))}
          </Select>
          <Select
            placeholder="品牌筛选"
            style={{ width: 150 }}
            allowClear
            onChange={(value) => setFilters({ ...filters, brand: value })}
          >
            {brands.map((b) => (
              <Option key={b.id} value={b.id}>{b.name}</Option>
            ))}
          </Select>
          <Select
            placeholder="调出仓库"
            style={{ width: 150 }}
            allowClear
            onChange={(value) => setFilters({ ...filters, from_warehouse: value })}
          >
            {warehouses.map((w) => (
              <Option key={w.id} value={w.id}>{w.name}</Option>
            ))}
          </Select>
          <Select
            placeholder="调入仓库"
            style={{ width: 150 }}
            allowClear
            onChange={(value) => setFilters({ ...filters, to_warehouse: value })}
          >
            {warehouses.map((w) => (
              <Option key={w.id} value={w.id}>{w.name}</Option>
            ))}
          </Select>
          <Input.Search
            placeholder="搜索单号/标题"
            style={{ width: 200 }}
            onSearch={(value) => setFilters({ ...filters, search: value })}
            allowClear
          />
        </Space>
      </Card>

      <Table
        columns={columns}
        dataSource={orders}
        rowKey="id"
        loading={loading}
        pagination={{ pageSize: 20 }}
      />

      <Modal
        title="驳回调拨单"
        open={rejectModalVisible}
        onOk={handleReject}
        onCancel={() => setRejectModalVisible(false)}
      >
        <Form form={rejectForm} layout="vertical">
          <Form.Item
            name="reason"
            label="驳回原因"
            rules={[{ required: true, message: '请输入驳回原因' }]}
          >
            <Input.TextArea rows={4} placeholder="请输入驳回原因" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}

export default AllocationList
