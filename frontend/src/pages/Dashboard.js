import { useState, useEffect } from 'react';
import axios from 'axios';
import Layout from '@/components/Layout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Package, ShoppingBag, DollarSign, AlertTriangle, TrendingUp } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import UsageDashboard from '@/components/UsageDashboard';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function Dashboard({ user, onLogout }) {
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
      <div className="space-y-6" data-testid="dashboard-page">
        {/* Header */}
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Dashboard</h1>
          <p className="text-slate-600 mt-1">Overview of your commerce platform</p>
        </div>

        {/* Usage Dashboard */}
        <UsageDashboard user={user} />

        {/* Stats Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <Card className="border-slate-200" data-testid="stat-products">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-slate-600">Total Products</CardTitle>
              <Package className="w-4 h-4 text-slate-500" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-slate-900">{analytics?.total_products || 0}</div>
              <p className="text-xs text-slate-500 mt-1">Active in catalog</p>
            </CardContent>
          </Card>

          <Card className="border-slate-200" data-testid="stat-orders">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-slate-600">Total Orders</CardTitle>
              <ShoppingBag className="w-4 h-4 text-slate-500" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-slate-900">{analytics?.total_orders || 0}</div>
              <p className="text-xs text-slate-500 mt-1">All time</p>
            </CardContent>
          </Card>

          <Card className="border-slate-200" data-testid="stat-revenue">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-slate-600">Total Revenue</CardTitle>
              <DollarSign className="w-4 h-4 text-slate-500" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-slate-900">${analytics?.total_revenue || 0}</div>
              <p className="text-xs text-slate-500 mt-1">Gross revenue</p>
            </CardContent>
          </Card>

          <Card className="border-slate-200" data-testid="stat-low-inventory">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-slate-600">Low Inventory</CardTitle>
              <AlertTriangle className="w-4 h-4 text-amber-500" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-amber-600">
                {analytics?.low_inventory_products?.length || 0}
              </div>
              <p className="text-xs text-slate-500 mt-1">Products below 10 units</p>
            </CardContent>
          </Card>
        </div>

        {/* Orders by Status */}
        <Card className="border-slate-200" data-testid="orders-by-status">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="w-5 h-5" />
              Orders by Status
            </CardTitle>
            <CardDescription>Current distribution of order statuses</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex flex-wrap gap-4">
              {analytics?.orders_by_status && Object.keys(analytics.orders_by_status).length > 0 ? (
                Object.entries(analytics.orders_by_status).map(([status, count]) => (
                  <div key={status} className="flex items-center gap-2">
                    <Badge variant="outline" className="capitalize">
                      {status}
                    </Badge>
                    <span className="text-2xl font-bold text-slate-900">{count}</span>
                  </div>
                ))
              ) : (
                <p className="text-slate-500">No orders yet</p>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Low Inventory Alert */}
        {analytics?.low_inventory_products && analytics.low_inventory_products.length > 0 && (
          <Card className="border-amber-200 bg-amber-50" data-testid="low-inventory-alert">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-amber-800">
                <AlertTriangle className="w-5 h-5" />
                Low Inventory Alert
              </CardTitle>
              <CardDescription>Products running low on stock</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {analytics.low_inventory_products.slice(0, 5).map((product) => (
                  <div
                    key={product.id}
                    className="flex items-center justify-between p-3 bg-white rounded-lg border border-amber-200"
                    data-testid={`low-inventory-product-${product.id}`}
                  >
                    <div>
                      <p className="font-medium text-slate-900">{product.title}</p>
                      <p className="text-sm text-slate-600">SKU: {product.id}</p>
                    </div>
                    <Badge variant="destructive">{product.inventory_quantity} left</Badge>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </Layout>
  );
}
