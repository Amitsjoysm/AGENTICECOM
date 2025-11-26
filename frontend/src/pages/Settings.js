import { useState, useEffect } from 'react';
import axios from 'axios';
import Layout from '@/components/Layout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import { toast } from 'sonner';
import { Settings as SettingsIcon, Key, Webhook, Bot, CheckCircle, AlertCircle } from 'lucide-react';
import { Switch } from '@/components/ui/switch';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function Settings({ user, onLogout }) {
  const [config, setConfig] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    fetchConfig();
  }, []);

  const fetchConfig = async () => {
    try {
      const response = await axios.get(`${API}/config`);
      setConfig(response.data);
    } catch (error) {
      toast.error('Failed to load configuration');
    } finally {
      setLoading(false);
    }
  };

  const handleSaveConfig = async (updates) => {
    setSaving(true);
    try {
      await axios.put(`${API}/config`, updates);
      toast.success('Configuration updated successfully');
      fetchConfig();
    } catch (error) {
      toast.error('Failed to update configuration');
    } finally {
      setSaving(false);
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
      <div className="space-y-6">
        {/* Header */}
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Settings</h1>
          <p className="text-slate-600 mt-1">Configure your platform integrations and features</p>
        </div>

        <Tabs defaultValue="general" className="space-y-4">
          <TabsList>
            <TabsTrigger value="general">General</TabsTrigger>
            <TabsTrigger value="integrations">Integrations</TabsTrigger>
            <TabsTrigger value="webhooks">Webhooks</TabsTrigger>
          </TabsList>

          {/* General Settings */}
          <TabsContent value="general" className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <SettingsIcon className="w-5 h-5" />
                  Platform Configuration
                </CardTitle>
                <CardDescription>
                  Basic platform settings and preferences
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-4">
                  <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                    <div>
                      <p className="font-medium text-slate-900">Platform Status</p>
                      <p className="text-sm text-slate-600">All systems operational</p>
                    </div>
                    <Badge className="bg-green-600">Active</Badge>
                  </div>
                  
                  <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                    <div>
                      <p className="font-medium text-slate-900">API Version</p>
                      <p className="text-sm text-slate-600">ACP v1.0 Compliant</p>
                    </div>
                    <Badge variant="outline">v1.0</Badge>
                  </div>

                  <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                    <div>
                      <p className="font-medium text-slate-900">Environment</p>
                      <p className="text-sm text-slate-600">Production ready</p>
                    </div>
                    <Badge className="bg-blue-600">Production</Badge>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Integrations */}
          <TabsContent value="integrations" className="space-y-4">
            {/* Stripe Integration */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Key className="w-5 h-5" />
                  Stripe Integration
                </CardTitle>
                <CardDescription>
                  Configure Stripe for payment processing
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center justify-between p-4 bg-slate-50 rounded-lg">
                    <div>
                      <p className="font-medium text-slate-900">Status</p>
                      <p className="text-sm text-slate-600">
                        {config?.stripe_enabled ? 'Connected' : 'Not configured'}
                      </p>
                    </div>
                    {config?.stripe_enabled ? (
                      <CheckCircle className="w-6 h-6 text-green-600" />
                    ) : (
                      <AlertCircle className="w-6 h-6 text-amber-600" />
                    )}
                  </div>
                  
                  <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
                    <p className="text-sm text-blue-900 mb-2">
                      <strong>Setup Instructions:</strong>
                    </p>
                    <ol className="text-sm text-blue-800 space-y-1 list-decimal list-inside">
                      <li>Create a Stripe account at stripe.com</li>
                      <li>Get your API keys from the Stripe Dashboard</li>
                      <li>Set STRIPE_SECRET_KEY in environment variables</li>
                      <li>Configure webhook endpoint in Stripe Dashboard</li>
                    </ol>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* LLM Integration */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Bot className="w-5 h-5" />
                  AI/LLM Integration
                </CardTitle>
                <CardDescription>
                  Configure AI models for orchestrator and feed enhancement
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div className="p-4 bg-slate-50 rounded-lg">
                      <p className="font-medium text-slate-900 mb-2">OpenAI</p>
                      <Badge variant={config?.openai_enabled ? 'default' : 'outline'}>
                        {config?.openai_enabled ? 'Active' : 'Inactive'}
                      </Badge>
                    </div>
                    <div className="p-4 bg-slate-50 rounded-lg">
                      <p className="font-medium text-slate-900 mb-2">Anthropic (Claude)</p>
                      <Badge variant={config?.anthropic_enabled ? 'default' : 'outline'}>
                        {config?.anthropic_enabled ? 'Active' : 'Inactive'}
                      </Badge>
                    </div>
                    <div className="p-4 bg-slate-50 rounded-lg">
                      <p className="font-medium text-slate-900 mb-2">Groq</p>
                      <Badge variant={config?.groq_enabled ? 'default' : 'outline'}>
                        {config?.groq_enabled ? 'Active' : 'Inactive'}
                      </Badge>
                    </div>
                    <div className="p-4 bg-slate-50 rounded-lg">
                      <p className="font-medium text-slate-900 mb-2">Grok (xAI)</p>
                      <Badge variant={config?.grok_enabled ? 'default' : 'outline'}>
                        {config?.grok_enabled ? 'Active' : 'Inactive'}
                      </Badge>
                    </div>
                  </div>

                  <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
                    <p className="text-sm text-blue-900 mb-2">
                      <strong>Setup Instructions:</strong>
                    </p>
                    <p className="text-sm text-blue-800">
                      Set API keys in environment variables (OPENAI_API_KEY, ANTHROPIC_API_KEY, GROQ_API_KEY, GROK_API_KEY) 
                      or use Emergent Universal LLM Key for OpenAI, Anthropic, and Google models.
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Webhooks */}
          <TabsContent value="webhooks" className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Webhook className="w-5 h-5" />
                  Webhook Endpoints
                </CardTitle>
                <CardDescription>
                  Configure these URLs in your external integrations
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="space-y-2">
                    <Label>Stripe Webhook URL</Label>
                    <div className="flex gap-2">
                      <Input
                        value={`${BACKEND_URL}/api/webhooks/stripe`}
                        readOnly
                        className="font-mono text-sm"
                      />
                      <Button
                        variant="outline"
                        onClick={() => {
                          navigator.clipboard.writeText(`${BACKEND_URL}/api/webhooks/stripe`);
                          toast.success('Copied to clipboard');
                        }}
                      >
                        Copy
                      </Button>
                    </div>
                    <p className="text-xs text-slate-600">
                      Add this URL to your Stripe Dashboard under Developers → Webhooks
                    </p>
                  </div>

                  <div className="space-y-2">
                    <Label>OpenAI ACP Webhook URL</Label>
                    <div className="flex gap-2">
                      <Input
                        value={`${BACKEND_URL}/api/webhooks/openai`}
                        readOnly
                        className="font-mono text-sm"
                      />
                      <Button
                        variant="outline"
                        onClick={() => {
                          navigator.clipboard.writeText(`${BACKEND_URL}/api/webhooks/openai`);
                          toast.success('Copied to clipboard');
                        }}
                      >
                        Copy
                      </Button>
                    </div>
                    <p className="text-xs text-slate-600">
                      Provide this URL when applying for ChatGPT Instant Checkout
                    </p>
                  </div>

                  <div className="space-y-2">
                    <Label>Product Feed URL</Label>
                    <div className="flex gap-2">
                      <Input
                        value={`${BACKEND_URL}/api/feeds/current`}
                        readOnly
                        className="font-mono text-sm"
                      />
                      <Button
                        variant="outline"
                        onClick={() => {
                          navigator.clipboard.writeText(`${BACKEND_URL}/api/feeds/current`);
                          toast.success('Copied to clipboard');
                        }}
                      >
                        Copy
                      </Button>
                    </div>
                    <p className="text-xs text-slate-600">
                      Submit this URL in your OpenAI merchant application
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </Layout>
  );
}
