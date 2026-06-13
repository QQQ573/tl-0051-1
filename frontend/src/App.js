import React from 'react'
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import AllocationList from './pages/AllocationList'
import AllocationDetail from './pages/AllocationDetail'
import AllocationCreate from './pages/AllocationCreate'
import Layout from './components/Layout'
import { Spin } from 'antd'

function PrivateRoute({ children }) {
  const { user, loading } = useAuth()
  if (loading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh' }}>
        <Spin size="large" />
      </div>
    )
  }
  return user ? children : <Navigate to="/login" />
}

function AppContent() {
  return (
    <Router>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route
          path="/"
          element={
            <PrivateRoute>
              <Layout />
            </PrivateRoute>
          }
        >
          <Route index element={<Navigate to="/dashboard" replace />} />
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="allocations" element={<AllocationList />} />
          <Route path="allocations/create" element={<AllocationCreate />} />
          <Route path="allocations/:id" element={<AllocationDetail />} />
          <Route path="allocations/:id/edit" element={<AllocationCreate />} />
        </Route>
      </Routes>
    </Router>
  )
}

function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  )
}

export default App
