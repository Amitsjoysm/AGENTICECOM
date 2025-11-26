import { useState, useEffect } from 'react';
import axios from 'axios';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';
import { Badge } from '@/components/ui/badge';
import { CreditCard, Package, ShoppingCart, TrendingUp, AlertCircle } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function UsageDashboard({ user }) {
  const [usage, setUsage] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (user) {
      fetchUsage();
    }
  }, [user]);

  const fetchUsage = async () => {
    try {
      const response = await axios.get(`${API}/usage/${user.id}`);
      setUsage(response.data);
    } catch (error) {
      console.error('Failed to fetch usage data:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <Card className="border-slate-200">
        <CardContent className="flex items-center justify-center py-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
        </CardContent>
      </Card>
    );
  }

  if (!usage) {
    return null;
  }

  const planLimits = {
    starter: { products: 100, checkouts: 1000 },
    pro: { products: 1000, checkouts: 10000 },
    enterprise: { products: 999999, checkouts: 999999 }
  };

  const currentPlan = user.plan_type || 'starter';
  const limits = planLimits[currentPlan];
  const productUsage = (usage.products_count / limits.products) * 100;
  const checkoutUsage = (usage.checkouts_count / limits.checkouts) * 100;

  return (
    <div className="space-y-6">
      {/* Plan Info Card */}
      <Card className="border-blue-200 bg-gradient-to-br from-blue-50 to-white">
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <CreditCard className="w-5 h-5 text-blue-600" />
              Current Plan
            </CardTitle>
            <Badge className="capitalize bg-blue-600 text-white">
              {currentPlan}
            </Badge>
          </div>
          <CardDescription>Your subscription and usage details</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-slate-700">Credits Available</span>
              <span className="text-2xl font-bold text-blue-600">{user.credits || 0}</span>
            </div>
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-600">Monthly Resets</span>
              <span className="text-slate-900">1st of every month</span>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Usage Metrics */}
      <div className="grid md:grid-cols-2 gap-6">
        {/* Product Usage */}
        <Card className="border-slate-200">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <Package className="w-5 h-5" />
              Product Usage
            </CardTitle>
            <CardDescription>
              {usage.products_count} of {limits.products === 999999 ? 'Unlimited' : limits.products} products
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              <Progress value={Math.min(productUsage, 100)} className="h-2" />
              <div className="flex justify-between text-sm">
                <span className="text-slate-600">
                  {Math.round(productUsage)}% Used
                </span>
                {productUsage > 80 && (
                  <span className="text-amber-600 flex items-center gap-1">
                    <AlertCircle className="w-4 h-4" />
                    Approaching limit
                  </span>
                )}
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Checkout Usage */}
        <Card className="border-slate-200">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <ShoppingCart className="w-5 h-5" />
              Checkout Usage
            </CardTitle>
            <CardDescription>
              {usage.checkouts_count} of {limits.checkouts === 999999 ? 'Unlimited' : limits.checkouts} checkouts
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              <Progress value={Math.min(checkoutUsage, 100)} className="h-2" />
              <div className="flex justify-between text-sm">
                <span className="text-slate-600">
                  {Math.round(checkoutUsage)}% Used
                </span>
                {checkoutUsage > 80 && (
                  <span className="text-amber-600 flex items-center gap-1">
                    <AlertCircle className="w-4 h-4" />
                    Approaching limit
                  </span>
                )}
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Revenue Tracking */}
      {usage.total_revenue > 0 && (
        <Card className="border-slate-200">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="w-5 h-5" />
              Revenue Analytics
            </CardTitle>
            <CardDescription>Month-to-date performance</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-3 gap-4">
              <div className="text-center p-4 bg-slate-50 rounded-lg">
                <p className="text-2xl font-bold text-slate-900">
                  ${(usage.total_revenue / 100).toFixed(2)}
                </p>
                <p className="text-xs text-slate-600 mt-1">Total Revenue</p>
              </div>
              <div className="text-center p-4 bg-slate-50 rounded-lg">
                <p className="text-2xl font-bold text-slate-900">
                  {usage.checkouts_count}
                </p>
                <p className="text-xs text-slate-600 mt-1">Checkouts</p>
              </div>
              <div className="text-center p-4 bg-slate-50 rounded-lg">
                <p className="text-2xl font-bold text-slate-900">
                  ${usage.checkouts_count > 0 ? (usage.total_revenue / usage.checkouts_count / 100).toFixed(2) : '0.00'}
                </p>
                <p className="text-xs text-slate-600 mt-1">Avg. Order</p>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Upgrade Warning */}
      {(productUsage > 90 || checkoutUsage > 90) && currentPlan !== 'enterprise' && (
        <Card className="border-amber-200 bg-amber-50">
          <CardContent className="flex items-center gap-3 p-4">
            <AlertCircle className="w-6 h-6 text-amber-600" />
            <div>
              <p className="font-semibold text-amber-900">Usage Limit Warning</p>
              <p className="text-sm text-amber-700">
                You're approaching your plan limits. Consider upgrading to continue seamlessly.
              </p>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
