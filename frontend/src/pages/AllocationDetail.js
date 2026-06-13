import React, { useState, useEffect, useRef } from 'react'
import {
  Descriptions, Card, Table, Tag, Button, Space, Form, Input, Modal,
  message, Upload, List, Timeline, Divider, Row, Col, Statistic, Popconfirm
} from 'antd'
import {
  ArrowLeftOutlined, UploadOutlined, DownloadOutlined,
  EnvironmentOutlined, PlusOutlined, EditOutlined, RocketOutlined
} from '@ant-design/icons'
import { useNavigate, useParams } from 'react-router-dom'
import ReactECharts from 'echarts-for-react'
import {
  allocationAPI, gpsAPI, attachmentAPI
} from '../services/api'
import { useAuth } from '../context/AuthContext'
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

function AllocationDetail() {
  const navigate = useNavigate()
  const { id } = useParams()
  const { user } = useAuth()
  const [allocation, setAllocation] = useState(null)
  const [gpsPoints, setGpsPoints] = useState([])
  const [attachments, setAttachments] = useState([])
  const [loading, setLoading] = useState(true)
  const [gpsModalVisible, setGpsModalVisible] = useState(false)
  const [rejectModalVisible, setRejectModalVisible] = useState(false)
  const [mockLoading, setMockLoading] = useState(false)
  const [gpsForm] = Form.useForm()
  const [rejectForm] = Form.useForm()
  const chartRef = useRef(null)

  useEffect(() => {
    fetchData()
  }, [id])

  const fetchData = async () => {
    setLoading(true)
    try {
      const [allocRes, gpsRes, attRes] = await Promise.all([
        allocationAPI.get(id),
        gpsAPI.getPoints(id),
        attachmentAPI.getByAllocation(id),
      ])
      setAllocation(allocRes.data)
      setGpsPoints(gpsRes.data.results || gpsRes.data)
      setAttachments(attRes.data.results || attRes.data)
    } catch (error) {
      message.error('获取数据失败')
    } finally {
      setLoading(false)
    }
  }

  const handleAction = async (action, extraData = {}) => {
    try {
      const actions = {
        submit: allocationAPI.submit,
        brand_approve: allocationAPI.brandApprove,
        reject: allocationAPI.reject,
        outbound: allocationAPI.outbound,
        deliver: allocationAPI.deliver,
      }

      await actions[action](id, { version: allocation.version, ...extraData })
      message.success('操作成功')
      fetchData()
    } catch (error) {
      if (error.response?.status === 409) {
        message.error(`并发冲突，当前版本: ${error.response.data.current_version}，请刷新后重试`)
      } else {
        message.error(error.response?.data?.detail || '操作失败')
      }
    }
  }

  const handleAddGps = async () => {
    try {
      const values = await gpsForm.validateFields()
      await gpsAPI.addPoint({
        allocation: id,
        ...values,
      })
      message.success('GPS点添加成功')
      setGpsModalVisible(false)
      gpsForm.resetFields()
      fetchData()
    } catch (error) {
      message.error(error.response?.data?.detail || '添加失败')
    }
  }

  const handleMockRoute = async () => {
    setMockLoading(true)
    try {
      const response = await gpsAPI.mockRoute({
        allocation: id,
        num_points: 20,
      })
      message.success(response.data.message)
      fetchData()
    } catch (error) {
      message.error(error.response?.data?.detail || '生成Mock轨迹失败')
    } finally {
      setMockLoading(false)
    }
  }

  const handleReject = async () => {
    try {
      const values = await rejectForm.validateFields()
      await handleAction('reject', { reject_reason: values.reason })
      setRejectModalVisible(false)
      rejectForm.resetFields()
    } catch (error) {
      console.error('驳回失败:', error)
    }
  }

  const handleUpload = async (file) => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('allocation', id)

    try {
      await attachmentAPI.upload(formData)
      message.success('上传成功')
      fetchData()
    } catch (error) {
      message.error('上传失败')
    }
    return false
  }

  const handleDownload = async (attachmentId) => {
    try {
      const response = await attachmentAPI.getDownloadUrl(attachmentId)
      window.open(response.data.download_url, '_blank')
    } catch (error) {
      message.error('获取下载链接失败')
    }
  }

  const getMapOption = () => {
    if (gpsPoints.length === 0) return {}

    const points = gpsPoints
      .sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp))
      .map(p => [parseFloat(p.longitude), parseFloat(p.latitude)])

    const temperatures = gpsPoints
      .sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp))
      .map(p => p.temperature || 0)

    return {
      tooltip: {
        trigger: 'axis',
        formatter: (params) => {
          const idx = params[0].dataIndex
          const point = gpsPoints.sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp))[idx]
          return `
            时间: ${dayjs(point.timestamp).format('YYYY-MM-DD HH:mm')}<br/>
            温度: ${point.temperature || '-'}°C<br/>
            速度: ${point.speed || '-'} km/h
          `
        }
      },
      xAxis: {
        type: 'category',
        data: gpsPoints
          .sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp))
          .map(p => dayjs(p.timestamp).format('MM-DD HH:mm')),
      },
      yAxis: {
        type: 'value',
        name: '温度(°C)',
        min: -20,
        max: 10,
      },
      series: [{
        data: temperatures,
        type: 'line',
        smooth: true,
        areaStyle: {},
        markLine: {
          data: [
            { yAxis: -18, name: '标准温度', lineStyle: { color: 'red' } }
          ]
        }
      }]
    }
  }

  const getTimelineEvents = () => {
    if (!allocation) return []
    const events = []

    events.push({
      color: 'blue',
      children: `创建 - ${allocation.created_by_name} - ${dayjs(allocation.created_at).format('YYYY-MM-DD HH:mm')}`,
    })

    if (allocation.status !== 'draft') {
      events.push({
        color: 'green',
        children: `提交 - ${dayjs(allocation.created_at).format('YYYY-MM-DD HH:mm')}`,
      })
    }

    if (allocation.brand_confirm_at) {
      events.push({
        color: 'green',
        children: `品牌确认 - ${allocation.brand_confirm_by?.username || ''} - ${dayjs(allocation.brand_confirm_at).format('YYYY-MM-DD HH:mm')}`,
      })
    }

    if (allocation.outbound_at) {
      events.push({
        color: 'orange',
        children: `出库 - ${allocation.outbound_by?.username || ''} - ${dayjs(allocation.outbound_at).format('YYYY-MM-DD HH:mm')}`,
      })
    }

    if (allocation.delivered_at) {
      events.push({
        color: 'green',
        children: `签收 - ${allocation.delivered_by?.username || ''} - ${dayjs(allocation.delivered_at).format('YYYY-MM-DD HH:mm')}`,
      })
    }

    if (allocation.rejected_at) {
      events.push({
        color: 'red',
        children: `驳回 - ${allocation.rejected_by?.username || ''} - ${dayjs(allocation.rejected_at).format('YYYY-MM-DD HH:mm')} - ${allocation.reject_reason}`,
      })
    }

    return events.reverse()
  }

  const getActionButtons = () => {
    if (!allocation) return null
    const buttons = []

    if (allocation.status === 'draft' && ['central_kitchen', 'brand_purchaser'].includes(user?.role)) {
      buttons.push(
        <Button
          type="primary"
          icon={<EditOutlined />}
          onClick={() => navigate(`/allocations/${id}/edit`)}
          key="edit"
        >
          编辑
        </Button>
      )
      buttons.push(
        <Button
          type="primary"
          onClick={() => handleAction('submit')}
          key="submit"
        >
          提交审批
        </Button>
      )
    }

    if (allocation.status === 'pending_brand') {
      if (user?.role === 'brand_purchaser') {
        buttons.push(
          <Button
            type="primary"
            onClick={() => handleAction('brand_approve')}
            key="approve"
          >
            品牌确认
          </Button>
        )
      }
      if (['brand_purchaser', 'central_kitchen'].includes(user?.role)) {
        buttons.push(
          <Button
            danger
            onClick={() => setRejectModalVisible(true)}
            key="reject"
          >
            驳回
          </Button>
        )
      }
    }

    if (allocation.status === 'pending_outbound' && user?.role === 'central_kitchen') {
      buttons.push(
        <Button
          type="primary"
          onClick={() => handleAction('outbound')}
          key="outbound"
        >
          确认出库
        </Button>
      )
      buttons.push(
        <Button
          danger
          onClick={() => setRejectModalVisible(true)}
          key="reject"
        >
          驳回
        </Button>
      )
    }

    if (allocation.status === 'in_transit') {
      if (user?.role === 'logistics') {
        buttons.push(
          <Popconfirm
            title="生成Mock轨迹?"
            description="将生成20个模拟GPS轨迹点用于测试"
            onConfirm={handleMockRoute}
            okText="确认"
            cancelText="取消"
          >
            <Button
              icon={<RocketOutlined />}
              loading={mockLoading}
              key="mock"
            >
              Mock轨迹
            </Button>
          </Popconfirm>
        )
        buttons.push(
          <Button
            type="primary"
            icon={<EnvironmentOutlined />}
            onClick={() => setGpsModalVisible(true)}
            key="add-gps"
          >
            录入GPS
          </Button>
        )
        buttons.push(
          <Button
            type="primary"
            onClick={() => handleAction('deliver')}
            key="deliver"
          >
            确认签收
          </Button>
        )
      }
    }

    return <Space>{buttons}</Space>
  }

  const itemColumns = [
    { title: 'SKU编码', dataIndex: 'sku_code', key: 'sku_code' },
    { title: '商品名称', dataIndex: 'sku_name', key: 'sku_name' },
    { title: '批次号', dataIndex: 'batch_no', key: 'batch_no' },
    { title: '调拨数量', dataIndex: 'quantity', key: 'quantity' },
    { title: '单价', dataIndex: 'unit_price', key: 'unit_price', render: (v) => `¥${v}` },
    { title: '小计', key: 'subtotal', render: (_, record) => `¥${(record.quantity * record.unit_price).toFixed(2)}` },
  ]

  if (loading) {
    return <div style={{ textAlign: 'center', padding: 40 }}>加载中...</div>
  }

  if (!allocation) {
    return <div style={{ textAlign: 'center', padding: 40 }}>未找到调拨单</div>
  }

  return (
    <div>
      <Space style={{ marginBottom: 16 }}>
        <Button icon={<ArrowLeftOutlined />} onClick={() => navigate('/allocations')}>
          返回列表
        </Button>
        <h2 style={{ margin: 0 }}>调拨单详情</h2>
        <Tag color={STATUS_COLORS[allocation.status]} style={{ marginLeft: 8 }}>
          {STATUS_LABELS[allocation.status]}
        </Tag>
        <span style={{ marginLeft: 'auto' }}>
          版本号: v{allocation.version}
        </span>
      </Space>

      <Space style={{ marginBottom: 16, width: '100%', justifyContent: 'flex-end' }}>
        {getActionButtons()}
      </Space>

      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col span={6}>
          <Card>
            <Statistic title="调出仓库" value={allocation.from_warehouse_name} />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic title="调入仓库" value={allocation.to_warehouse_name} />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic title="品牌" value={allocation.brand_name} />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic title="创建人" value={allocation.created_by_name} />
          </Card>
        </Col>
      </Row>

      <Card title="基本信息" style={{ marginBottom: 16 }}>
        <Descriptions column={3}>
          <Descriptions.Item label="调拨单号">{allocation.order_no}</Descriptions.Item>
          <Descriptions.Item label="标题">{allocation.title}</Descriptions.Item>
          <Descriptions.Item label="状态">
            <Tag color={STATUS_COLORS[allocation.status]}>{STATUS_LABELS[allocation.status]}</Tag>
          </Descriptions.Item>
          <Descriptions.Item label="创建时间">{dayjs(allocation.created_at).format('YYYY-MM-DD HH:mm')}</Descriptions.Item>
          <Descriptions.Item label="更新时间">{dayjs(allocation.updated_at).format('YYYY-MM-DD HH:mm')}</Descriptions.Item>
          <Descriptions.Item label="最后GPS更新">
            {allocation.last_gps_update ? dayjs(allocation.last_gps_update).format('YYYY-MM-DD HH:mm') : '-'}
          </Descriptions.Item>
          {allocation.remark && (
            <Descriptions.Item label="备注" span={3}>{allocation.remark}</Descriptions.Item>
          )}
        </Descriptions>
      </Card>

      <Card title="调拨明细" style={{ marginBottom: 16 }}>
        <Table
          columns={itemColumns}
          dataSource={allocation.items}
          rowKey="id"
          pagination={false}
          summary={(pageData) => {
            const total = pageData.reduce((sum, item) => sum + item.quantity * item.unit_price, 0)
            return (
              <Table.Summary.Row>
                <Table.Summary.Cell colSpan={5} style={{ textAlign: 'right' }}>合计：</Table.Summary.Cell>
                <Table.Summary.Cell><strong>¥{total.toFixed(2)}</strong></Table.Summary.Cell>
              </Table.Summary.Row>
            )
          }}
        />
      </Card>

      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col span={12}>
          <Card title="GPS温度监控" style={{ height: '100%' }}>
            {gpsPoints.length > 0 ? (
              <ReactECharts option={getMapOption()} style={{ height: 300 }} ref={chartRef} />
            ) : (
              <div style={{ textAlign: 'center', padding: 60, color: '#999' }}>
                暂无GPS数据
              </div>
            )}
          </Card>
        </Col>
        <Col span={12}>
          <Card title="审批流程" style={{ height: '100%' }}>
            <Timeline mode="left" items={getTimelineEvents()} />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]}>
        <Col span={12}>
          <Card
            title="GPS轨迹点"
            extra={
              allocation.status === 'in_transit' && user?.role === 'logistics' && (
                <Space>
                  <Popconfirm
                    title="生成Mock轨迹?"
                    description="将生成20个模拟GPS轨迹点用于测试"
                    onConfirm={handleMockRoute}
                    okText="确认"
                    cancelText="取消"
                  >
                    <Button
                      type="dashed"
                      size="small"
                      icon={<RocketOutlined />}
                      loading={mockLoading}
                    >
                      Mock
                    </Button>
                  </Popconfirm>
                  <Button
                    type="primary"
                    size="small"
                    icon={<PlusOutlined />}
                    onClick={() => setGpsModalVisible(true)}
                  >
                    添加
                  </Button>
                </Space>
              )
            }
          >
            {gpsPoints.length > 0 ? (
              <List
                dataSource={[...gpsPoints].sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp))}
                renderItem={(item) => (
                  <List.Item>
                    <List.Item.Meta
                      avatar={<EnvironmentOutlined style={{ color: '#1890ff', fontSize: 20 }} />}
                      title={dayjs(item.timestamp).format('YYYY-MM-DD HH:mm:ss')}
                      description={
                        <span>
                          纬度: {item.latitude}, 经度: {item.longitude}
                          {item.temperature != null && ` | 温度: ${item.temperature}°C`}
                          {item.speed != null && ` | 速度: ${item.speed}km/h`}
                          {item.remark && ` | ${item.remark}`}
                        </span>
                      }
                    />
                  </List.Item>
                )}
              />
            ) : (
              <div style={{ textAlign: 'center', padding: 20, color: '#999' }}>
                暂无GPS轨迹数据
              </div>
            )}
          </Card>
        </Col>
        <Col span={12}>
          <Card
            title="附件"
            extra={
              <Upload
                beforeUpload={handleUpload}
                showUploadList={false}
              >
                <Button type="primary" size="small" icon={<UploadOutlined />}>
                  上传附件
                </Button>
              </Upload>
            }
          >
            {attachments.length > 0 ? (
              <List
                dataSource={attachments}
                renderItem={(item) => (
                  <List.Item
                    actions={[
                      <Button
                        type="link"
                        icon={<DownloadOutlined />}
                        onClick={() => handleDownload(item.id)}
                      >
                        下载
                      </Button>
                    ]}
                  >
                    <List.Item.Meta
                      title={item.file_name}
                      description={
                        <span>
                          大小: {(item.size / 1024).toFixed(2)} KB |
                          上传人: {item.uploaded_by_name} |
                          {dayjs(item.uploaded_at).format('YYYY-MM-DD HH:mm')}
                        </span>
                      }
                    />
                  </List.Item>
                )}
              />
            ) : (
              <div style={{ textAlign: 'center', padding: 20, color: '#999' }}>
                暂无附件
              </div>
            )}
          </Card>
        </Col>
      </Row>

      <Modal
        title="录入GPS轨迹点"
        open={gpsModalVisible}
        onOk={handleAddGps}
        onCancel={() => setGpsModalVisible(false)}
      >
        <Form form={gpsForm} layout="vertical">
          <Row gutter={16}>
            <Col span={12}>
              <Form.Item
                name="latitude"
                label="纬度"
                rules={[{ required: true, message: '请输入纬度' }]}
              >
                <Input placeholder="如: 31.2304" />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item
                name="longitude"
                label="经度"
                rules={[{ required: true, message: '请输入经度' }]}
              >
                <Input placeholder="如: 121.4737" />
              </Form.Item>
            </Col>
          </Row>
          <Row gutter={16}>
            <Col span={12}>
              <Form.Item name="speed" label="速度(km/h)">
                <Input placeholder="可选" />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="temperature" label="温度(°C)">
                <Input placeholder="可选，如: -18" />
              </Form.Item>
            </Col>
          </Row>
          <Form.Item name="remark" label="备注">
            <Input.TextArea rows={2} placeholder="可选" />
          </Form.Item>
        </Form>
      </Modal>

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

export default AllocationDetail
