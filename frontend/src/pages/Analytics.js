import { useState, useEffect } from 'react';
import axios from 'axios';
import Layout from '@/components/Layout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { BarChart3, TrendingUp, Package, ShoppingBag, DollarSign } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function Analytics({ user, onLogout }) {
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchAnalytics();
  }, []);

  const fetchAnalytics = async () => {
    try {
      const response = await axios.get(`${API}/analytics/dashboard`);
      setAnalytics(response.data);
    } catch (error) {
      console.error('Failed to fetch analytics:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <Layout user={user} onLogout={onLogout}>
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
        </div>
      </Layout>
    );
  }

  return (
    <Layout user={user} onLogout={onLogout}>
      <div className="space-y-6" data-testid="analytics-page">
        {/* Header */}
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Analytics & Insights</h1>
          <p className="text-slate-600 mt-1">Detailed metrics and performance data</p>
        </div>

        {/* Key Metrics */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <Card className="border-slate-200 bg-gradient-to-br from-blue-50 to-white" data-testid="metric-products">
            <CardHeader className="pb-3">
              <div className="flex items-center justify-between">
                <Package className="w-10 h-10 text-blue-600" />
                <Badge variant="outline" className="text-blue-700 border-blue-300">
                  Catalog
                </Badge>
              </div>
            </CardHeader>
            <CardContent>
              <div className="text-4xl font-bold text-slate-900 mb-1">
                {analytics?.total_products || 0}
              </div>
              <p className="text-sm text-slate-600">Total Products</p>
            </CardContent>
          </Card>

          <Card className="border-slate-200 bg-gradient-to-br from-green-50 to-white" data-testid="metric-orders">
            <CardHeader className="pb-3">
              <div className="flex items-center justify-between">
                <ShoppingBag className="w-10 h-10 text-green-600" />
                <Badge variant="outline" className="text-green-700 border-green-300">
                  Orders
                </Badge>
              </div>
            </CardHeader>
            <CardContent>
              <div className="text-4xl font-bold text-slate-900 mb-1">
                {analytics?.total_orders || 0}
              </div>
              <p className="text-sm text-slate-600">Total Orders</p>
            </CardContent>
          </Card>

          <Card className="border-slate-200 bg-gradient-to-br from-purple-50 to-white" data-testid="metric-revenue">
            <CardHeader className="pb-3">
              <div className="flex items-center justify-between">
                <DollarSign className="w-10 h-10 text-purple-600" />
                <Badge variant="outline" className="text-purple-700 border-purple-300">
                  Revenue
                </Badge>
              </div>
            </CardHeader>
            <CardContent>
              <div className="text-4xl font-bold text-slate-900 mb-1">
                ${analytics?.total_revenue || 0}
              </div>
              <p className="text-sm text-slate-600">Gross Revenue</p>
            </CardContent>
          </Card>
        </div>

        {/* Order Status Distribution */}
        <Card className="border-slate-200" data-testid="order-status-distribution">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <BarChart3 className="w-5 h-5" />
              Order Status Distribution
            </CardTitle>
            <CardDescription>Breakdown of orders by their current status</CardDescription>
          </CardHeader>
          <CardContent>
            {analytics?.orders_by_status && Object.keys(analytics.orders_by_status).length > 0 ? (
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                {Object.entries(analytics.orders_by_status).map(([status, count]) => (
                  <div
                    key={status}
                    className="p-4 bg-slate-50 rounded-lg border border-slate-200"
                    data-testid={`status-${status}`}
                  >
                    <div className="text-3xl font-bold text-slate-900 mb-1">{count}</div>
                    <p className="text-sm text-slate-600 capitalize">{status}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-slate-500 text-center py-8">No order data available</p>
            )}
          </CardContent>
        </Card>

        {/* Performance Insights */}
        <div className="grid md:grid-cols-2 gap-6">
          <Card className="border-slate-200" data-testid="conversion-metrics">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <TrendingUp className="w-5 h-5" />
                Performance Metrics
              </CardTitle>
              <CardDescription>Key performance indicators</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="flex items-center justify-between p-3 bg-slate-50 rounded-lg">
                  <span className="text-slate-700">Average Order Value</span>
                  <span className="text-xl font-bold text-slate-900">
                    ${analytics?.total_orders > 0
                      ? (analytics.total_revenue / analytics.total_orders).toFixed(2)
                      : '0.00'
                    }
                  </span>
                </div>
                <div className="flex items-center justify-between p-3 bg-slate-50 rounded-lg">
                  <span className="text-slate-700">Products per Order</span>
                  <span className="text-xl font-bold text-slate-900">1.0</span>
                </div>
                <div className="flex items-center justify-between p-3 bg-slate-50 rounded-lg">
                  <span className="text-slate-700">Active Products</span>
                  <span className="text-xl font-bold text-slate-900">
                    {analytics?.total_products || 0}
                  </span>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="border-slate-200" data-testid="inventory-status">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Package className="w-5 h-5" />
                Inventory Status
              </CardTitle>
              <CardDescription>Stock level overview</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="flex items-center justify-between p-3 bg-green-50 rounded-lg border border-green-200">
                  <span className="text-green-700 font-medium">In Stock</span>
                  <span className="text-xl font-bold text-green-900">
                    {analytics?.total_products || 0}
                  </span>
                </div>
                <div className="flex items-center justify-between p-3 bg-amber-50 rounded-lg border border-amber-200">
                  <span className="text-amber-700 font-medium">Low Stock</span>
                  <span className="text-xl font-bold text-amber-900">
                    {analytics?.low_inventory_products?.length || 0}
                  </span>
                </div>
                <div className="flex items-center justify-between p-3 bg-red-50 rounded-lg border border-red-200">
                  <span className="text-red-700 font-medium">Out of Stock</span>
                  <span className="text-xl font-bold text-red-900">0</span>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </Layout>
  );
}
