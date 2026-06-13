import React, { useState, useEffect } from 'react'
import { Form, Input, Select, Button, Card, Table, InputNumber, message, Space, Divider } from 'antd'
import { PlusOutlined, MinusCircleOutlined, ArrowLeftOutlined } from '@ant-design/icons'
import { useNavigate, useParams } from 'react-router-dom'
import { allocationAPI, masterDataAPI } from '../services/api'
import dayjs from 'dayjs'

const { Option } = Select
const { TextArea } = Input

function AllocationCreate() {
  const navigate = useNavigate()
  const { id } = useParams()
  const [form] = Form.useForm()
  const [loading, setLoading] = useState(false)
  const [masterData, setMasterData] = useState({
    brands: [],
    warehouses: [],
    skus: [],
    skuBatches: [],
  })
  const [selectedFromWarehouse, setSelectedFromWarehouse] = useState(null)
  const [items, setItems] = useState([{ key: 0 }])

  const isEdit = !!id

  useEffect(() => {
    fetchMasterData()
    if (isEdit) {
      fetchAllocationDetail()
    }
  }, [id])

  useEffect(() => {
    if (selectedFromWarehouse) {
      fetchSkuBatches(selectedFromWarehouse)
    }
  }, [selectedFromWarehouse])

  const fetchMasterData = async () => {
    try {
      const [brandsRes, warehousesRes, skusRes] = await Promise.all([
        masterDataAPI.getBrands(),
        masterDataAPI.getWarehouses(),
        masterDataAPI.getSkus(),
      ])
      setMasterData({
        ...masterData,
        brands: brandsRes.data.results || brandsRes.data,
        warehouses: warehousesRes.data.results || warehousesRes.data,
        skus: skusRes.data.results || skusRes.data,
      })
    } catch (error) {
      message.error('获取基础数据失败')
    }
  }

  const fetchSkuBatches = async (warehouseId) => {
    try {
      const response = await masterDataAPI.getSkuBatches({ warehouse: warehouseId })
      setMasterData({ ...masterData, skuBatches: response.data.results || response.data })
    } catch (error) {
      message.error('获取批次数据失败')
    }
  }

  const fetchAllocationDetail = async () => {
    try {
      const response = await allocationAPI.get(id)
      const order = response.data
      form.setFieldsValue({
        title: order.title,
        brand: order.brand,
        from_warehouse: order.from_warehouse,
        to_warehouse: order.to_warehouse,
        remark: order.remark,
        version: order.version,
      })
      setSelectedFromWarehouse(order.from_warehouse)
      
      if (order.items && order.items.length > 0) {
        setItems(order.items.map((item, idx) => ({
          key: idx,
          sku_batch: item.sku_batch,
          sku: item.sku,
          quantity: item.quantity,
          unit_price: item.unit_price,
        })))
      }
    } catch (error) {
      message.error('获取调拨单详情失败')
    }
  }

  const addItem = () => {
    const newKey = items.length > 0 ? Math.max(...items.map(i => i.key)) + 1 : 0
    setItems([...items, { key: newKey }])
  }

  const removeItem = (key) => {
    if (items.length > 1) {
      setItems(items.filter(item => item.key !== key))
    } else {
      message.warning('至少需要一条明细')
    }
  }

  const updateItem = (key, field, value) => {
    setItems(items.map(item => {
      if (item.key === key) {
        const newItem = { ...item, [field]: value }
        if (field === 'sku_batch') {
          const batch = masterData.skuBatches.find(b => b.id === value)
          if (batch) {
            newItem.sku = batch.sku
          }
        }
        return newItem
      }
      return item
    }))
  }

  const onFinish = async (values) => {
    const validItems = items.filter(item => item.sku_batch && item.quantity > 0)
    if (validItems.length === 0) {
      message.error('请至少填写一条有效的调拨明细')
      return
    }

    setLoading(true)
    try {
      const payload = {
        ...values,
        items: validItems.map(item => ({
          sku_batch: item.sku_batch,
          quantity: item.quantity,
          unit_price: item.unit_price || 0,
        })),
      }

      if (isEdit) {
        await allocationAPI.update(id, payload)
        message.success('更新成功')
      } else {
        await allocationAPI.create(payload)
        message.success('创建成功')
      }
      navigate('/allocations')
    } catch (error) {
      if (error.response?.status === 409) {
        message.error(`并发冲突，当前版本: ${error.response.data.current_version}，请刷新后重试`)
      } else {
        message.error(error.response?.data?.detail || '操作失败')
      }
    } finally {
      setLoading(false)
    }
  }

  const itemColumns = [
    {
      title: 'SKU批次',
      dataIndex: 'sku_batch',
      key: 'sku_batch',
      render: (_, record) => (
        <Select
          placeholder="选择批次"
          style={{ width: 250 }}
          value={record.sku_batch}
          onChange={(value) => updateItem(record.key, 'sku_batch', value)}
          showSearch
          optionFilterProp="children"
        >
          {masterData.skuBatches.map(batch => (
            <Option key={batch.id} value={batch.id} disabled={batch.quantity <= 0}>
              {batch.batch_no} - {batch.sku_name} ({batch.quantity} {batch.sku?.unit || 'kg'})
              {batch.quantity <= 0 && ' - 库存不足'}
            </Option>
          ))}
        </Select>
      ),
    },
    {
      title: '调拨数量',
      dataIndex: 'quantity',
      key: 'quantity',
      render: (_, record) => (
        <InputNumber
          min={0}
          step={0.01}
          style={{ width: 150 }}
          value={record.quantity}
          onChange={(value) => updateItem(record.key, 'quantity', value)}
          placeholder="数量"
        />
      ),
    },
    {
      title: '单价',
      dataIndex: 'unit_price',
      key: 'unit_price',
      render: (_, record) => (
        <InputNumber
          min={0}
          step={0.01}
          style={{ width: 150 }}
          value={record.unit_price}
          onChange={(value) => updateItem(record.key, 'unit_price', value)}
          placeholder="单价"
          prefix="¥"
        />
      ),
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record) => (
        <Button
          type="text"
          danger
          icon={<MinusCircleOutlined />}
          onClick={() => removeItem(record.key)}
        />
      ),
    },
  ]

  return (
    <div>
      <Space style={{ marginBottom: 16 }}>
        <Button icon={<ArrowLeftOutlined />} onClick={() => navigate('/allocations')}>
          返回列表
        </Button>
        <h2 style={{ margin: 0 }}>{isEdit ? '编辑调拨单' : '创建调拨单'}</h2>
      </Space>

      <Form
        form={form}
        layout="vertical"
        onFinish={onFinish}
        initialValues={{ version: 1 }}
      >
        <Card title="基本信息" style={{ marginBottom: 16 }}>
          <Form.Item name="version" hidden>
            <Input />
          </Form.Item>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 16 }}>
            <Form.Item
              name="title"
              label="标题"
              rules={[{ required: true, message: '请输入标题' }]}
            >
              <Input placeholder="请输入调拨单标题" />
            </Form.Item>
            <Form.Item
              name="brand"
              label="品牌"
              rules={[{ required: true, message: '请选择品牌' }]}
            >
              <Select placeholder="选择品牌">
                {masterData.brands.map(brand => (
                  <Option key={brand.id} value={brand.id}>{brand.name}</Option>
                ))}
              </Select>
            </Form.Item>
            <Form.Item
              name="from_warehouse"
              label="调出仓库"
              rules={[{ required: true, message: '请选择调出仓库' }]}
            >
              <Select
                placeholder="选择调出仓库"
                onChange={(value) => {
                  setSelectedFromWarehouse(value)
                  setItems([{ key: 0 }])
                }}
              >
                {masterData.warehouses.map(wh => (
                  <Option key={wh.id} value={wh.id}>{wh.name}</Option>
                ))}
              </Select>
            </Form.Item>
            <Form.Item
              name="to_warehouse"
              label="调入仓库"
              rules={[{ required: true, message: '请选择调入仓库' }]}
            >
              <Select placeholder="选择调入仓库">
                {masterData.warehouses.filter(wh => wh.id !== selectedFromWarehouse).map(wh => (
                  <Option key={wh.id} value={wh.id}>{wh.name}</Option>
                ))}
              </Select>
            </Form.Item>
            <Form.Item
              name="remark"
              label="备注"
              style={{ gridColumn: 'span 2' }}
            >
              <TextArea rows={2} placeholder="备注信息" />
            </Form.Item>
          </div>
        </Card>

        <Card
          title="调拨明细"
          extra={
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={addItem}
              disabled={!selectedFromWarehouse}
            >
              添加明细
            </Button>
          }
          style={{ marginBottom: 16 }}
        >
          {!selectedFromWarehouse ? (
            <div style={{ textAlign: 'center', padding: 40, color: '#999' }}>
              请先选择调出仓库以显示可用批次
            </div>
          ) : (
            <Table
              columns={itemColumns}
              dataSource={items}
              rowKey="key"
              pagination={false}
              showHeader={true}
            />
          )}
        </Card>

        <Divider />

        <Form.Item>
          <Space>
            <Button type="primary" htmlType="submit" loading={loading}>
              {isEdit ? '保存修改' : '创建调拨单'}
            </Button>
            <Button onClick={() => navigate('/allocations')}>
              取消
            </Button>
          </Space>
        </Form.Item>
      </Form>
    </div>
  )
}

export default AllocationCreate
