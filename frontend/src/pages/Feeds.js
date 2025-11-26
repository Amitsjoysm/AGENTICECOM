import { useState, useEffect } from 'react';
import axios from 'axios';
import Layout from '@/components/Layout';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { toast } from 'sonner';
import { Download, Sparkles, FileJson, FileText, CheckCircle } from 'lucide-react';
import { Switch } from '@/components/ui/switch';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function Feeds({ user, onLogout }) {
  const [loading, setLoading] = useState(false);
  const [feedFormat, setFeedFormat] = useState('json');
  const [useAI, setUseAI] = useState(false);
  const [aiInstructions, setAiInstructions] = useState('');
  const [feedPreview, setFeedPreview] = useState(null);
  const [config, setConfig] = useState(null);

  useEffect(() => {
    fetchConfig();
  }, []);

  const fetchConfig = async () => {
    try {
      const response = await axios.get(`${API}/config`);
      setConfig(response.data);
    } catch (error) {
      console.error('Failed to fetch config:', error);
    }
  };

  const handleGenerateFeed = async () => {
    setLoading(true);
    try {
      const response = await axios.post(
        `${API}/feeds/generate`,
        {
          format: feedFormat,
          use_ai_enhancement: useAI
        },
        {
          responseType: feedFormat === 'csv' ? 'blob' : 'json'
        }
      );

      if (feedFormat === 'csv') {
        // Download CSV
        const blob = new Blob([response.data], { type: 'text/csv' });
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'product_feed.csv';
        a.click();
        toast.success('CSV feed downloaded');
      } else {
        // Show JSON preview
        setFeedPreview(JSON.stringify(response.data, null, 2));
        toast.success('Feed generated successfully');
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to generate feed');
    } finally {
      setLoading(false);
    }
  };

  const handleDownloadJSON = () => {
    if (!feedPreview) return;

    const blob = new Blob([feedPreview], { type: 'application/json' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'product_feed.json';
    a.click();
    toast.success('JSON feed downloaded');
  };

  const handleAIEnhance = async () => {
    if (!feedPreview) {
      toast.error('Generate a feed first');
      return;
    }

    setLoading(true);
    try {
      const currentFeed = JSON.parse(feedPreview);
      const response = await axios.post(`${API}/feeds/ai-enhance`, {
        products: currentFeed.products,
        instructions: aiInstructions || 'Enhance product titles and descriptions for conversational commerce'
      });

      setFeedPreview(JSON.stringify({ products: response.data.products }, null, 2));
      toast.success('Feed enhanced with AI');
    } catch (error) {
      toast.error('Failed to enhance feed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Layout user={user} onLogout={onLogout}>
      <div className="space-y-6" data-testid="feeds-page">
        {/* Header */}
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Feed Management</h1>
          <p className="text-slate-600 mt-1">Generate and manage product feeds for ChatGPT Instant Checkout</p>
        </div>

        {/* Feed Generator */}
        <div className="grid lg:grid-cols-2 gap-6">
          <Card className="border-slate-200" data-testid="feed-generator-card">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileJson className="w-5 h-5" />
                Generate Feed
              </CardTitle>
              <CardDescription>
                Create ACP-compliant product feeds in JSON or CSV format
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <Label>Feed Format</Label>
                <Select value={feedFormat} onValueChange={setFeedFormat}>
                  <SelectTrigger data-testid="feed-format-select">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="json">JSON</SelectItem>
                    <SelectItem value="csv">CSV</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              {config?.groq_enabled && (
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <Label htmlFor="ai-enhance" className="flex items-center gap-2">
                      <Sparkles className="w-4 h-4 text-purple-500" />
                      AI Enhancement
                    </Label>
                    <Switch
                      id="ai-enhance"
                      checked={useAI}
                      onCheckedChange={setUseAI}
                      data-testid="ai-enhancement-toggle"
                    />
                  </div>
                  {useAI && (
                    <div className="p-3 bg-purple-50 border border-purple-200 rounded-lg">
                      <p className="text-sm text-purple-800">
                        <CheckCircle className="w-4 h-4 inline mr-1" />
                        AI will optimize product titles and descriptions for conversational commerce
                      </p>
                    </div>
                  )}
                </div>
              )}

              <Button
                onClick={handleGenerateFeed}
                disabled={loading}
                className="w-full"
                data-testid="generate-feed-btn"
              >
                {loading ? 'Generating...' : 'Generate Feed'}
              </Button>
            </CardContent>
          </Card>

          {/* AI Enhancement Card */}
          {config?.groq_enabled && feedPreview && (
            <Card className="border-purple-200 bg-purple-50" data-testid="ai-enhancement-card">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Sparkles className="w-5 h-5 text-purple-600" />
                  AI Enhancement
                </CardTitle>
                <CardDescription>
                  Use Groq AI to enhance your product feed
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div>
                  <Label htmlFor="ai-instructions">Enhancement Instructions</Label>
                  <Textarea
                    id="ai-instructions"
                    placeholder="e.g., Make descriptions more compelling, focus on benefits, use professional tone..."
                    value={aiInstructions}
                    onChange={(e) => setAiInstructions(e.target.value)}
                    rows={4}
                    data-testid="ai-instructions-input"
                  />
                </div>
                <Button
                  onClick={handleAIEnhance}
                  disabled={loading}
                  className="w-full bg-purple-600 hover:bg-purple-700"
                  data-testid="ai-enhance-btn"
                >
                  {loading ? 'Enhancing...' : 'Enhance with AI'}
                </Button>
              </CardContent>
            </Card>
          )}
        </div>

        {/* Feed Preview */}
        {feedPreview && (
          <Card className="border-slate-200" data-testid="feed-preview-card">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <FileText className="w-5 h-5" />
                    Feed Preview
                  </CardTitle>
                  <CardDescription>JSON format preview</CardDescription>
                </div>
                <Button
                  onClick={handleDownloadJSON}
                  variant="outline"
                  size="sm"
                  data-testid="download-json-btn"
                >
                  <Download className="w-4 h-4 mr-2" />
                  Download JSON
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              <div className="bg-slate-900 text-green-400 p-4 rounded-lg overflow-x-auto" data-testid="feed-preview-content">
                <pre className="text-sm font-mono">{feedPreview}</pre>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Instructions */}
        <Card className="border-blue-200 bg-blue-50" data-testid="feed-instructions">
          <CardHeader>
            <CardTitle>Feed Integration Instructions</CardTitle>
            <CardDescription>How to use your product feed with ChatGPT Instant Checkout</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4 text-sm text-slate-700">
              <div>
                <h4 className="font-semibold mb-2">1. Generate Your Feed</h4>
                <p>Create a JSON or CSV feed with all your products. Enable AI enhancement for optimized descriptions.</p>
              </div>
              <div>
                <h4 className="font-semibold mb-2">2. Host the Feed</h4>
                <p>Upload the feed to an HTTPS endpoint that OpenAI can access. Update it regularly (recommended: every 15 minutes).</p>
              </div>
              <div>
                <h4 className="font-semibold mb-2">3. Submit to OpenAI</h4>
                <p>Apply for merchant access via OpenAI's merchant application form and provide your feed URL.</p>
              </div>
              <div>
                <h4 className="font-semibold mb-2">4. Implement Checkout Endpoints</h4>
                <p>Ensure your checkout endpoints (/api/checkout_sessions) are accessible and comply with ACP specification.</p>
              </div>
              <div className="pt-3 border-t">
                <p className="text-xs text-slate-600">
                  <strong>API Endpoints Available:</strong><br />
                  • POST /api/checkout_sessions - Create checkout session<br />
                  • POST /api/checkout_sessions/:id/complete - Complete checkout<br />
                  • POST /api/webhooks/stripe - Stripe webhook handler<br />
                  • POST /api/webhooks/openai - OpenAI webhook handler
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </Layout>
  );
}
