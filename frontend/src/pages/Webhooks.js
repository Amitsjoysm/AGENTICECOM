import { useState, useEffect } from 'react';
import axios from 'axios';
import Layout from '@/components/Layout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { toast } from 'sonner';
import { Webhook, RefreshCw, Clock, CheckCircle } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function Webhooks({ user, onLogout }) {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchLogs();
  }, []);

  const fetchLogs = async () => {
    try {
      const response = await axios.get(`${API}/webhooks/logs`);
      setLogs(response.data);
    } catch (error) {
      toast.error('Failed to fetch webhook logs');
    } finally {
      setLoading(false);
    }
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit'
    });
  };

  const getSourceColor = (source) => {
    return source === 'stripe' ? 'bg-purple-100 text-purple-800' : 'bg-green-100 text-green-800';
  };

  return (
    <Layout user={user} onLogout={onLogout}>
      <div className="space-y-6" data-testid="webhooks-page">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-slate-900">Webhook Logs</h1>
            <p className="text-slate-600 mt-1">Monitor incoming webhook events</p>
          </div>
          <Button onClick={fetchLogs} variant="outline" disabled={loading} data-testid="refresh-logs-btn">
            <RefreshCw className={`w-4 h-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </Button>
        </div>

        {/* Webhook Endpoints Info */}
        <Card className="border-blue-200 bg-blue-50" data-testid="webhook-info-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Webhook className="w-5 h-5" />
              Webhook Endpoints
            </CardTitle>
            <CardDescription>Configure these endpoints in your integrations</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              <div className="bg-white p-3 rounded-lg border border-blue-200">
                <p className="text-sm font-medium text-slate-900 mb-1">Stripe Webhook</p>
                <code className="text-xs text-slate-600 break-all">{BACKEND_URL}/api/webhooks/stripe</code>
              </div>
              <div className="bg-white p-3 rounded-lg border border-blue-200">
                <p className="text-sm font-medium text-slate-900 mb-1">OpenAI ACP Webhook</p>
                <code className="text-xs text-slate-600 break-all">{BACKEND_URL}/api/webhooks/openai</code>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Webhook Logs */}
        {loading ? (
          <div className="flex items-center justify-center h-64">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
          </div>
        ) : logs.length === 0 ? (
          <Card className="border-slate-200" data-testid="no-logs-message">
            <CardContent className="flex flex-col items-center justify-center py-12">
              <Webhook className="w-16 h-16 text-slate-300 mb-4" />
              <h3 className="text-lg font-semibold text-slate-900 mb-2">No webhook events yet</h3>
              <p className="text-slate-600">Webhook events will appear here as they are received</p>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-4">
            {logs.map((log) => (
              <Card key={log.id} className="border-slate-200" data-testid={`webhook-log-${log.id}`}>
                <CardHeader>
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-3 mb-2">
                        <CardTitle className="text-lg">{log.event_type}</CardTitle>
                        <Badge className={getSourceColor(log.source)}>
                          {log.source}
                        </Badge>
                        {log.processed && (
                          <Badge variant="outline" className="bg-green-50 text-green-700 border-green-200">
                            <CheckCircle className="w-3 h-3 mr-1" />
                            Processed
                          </Badge>
                        )}
                      </div>
                      <CardDescription className="flex items-center gap-2">
                        <Clock className="w-4 h-4" />
                        {formatDate(log.created_at)}
                      </CardDescription>
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  <div>
                    <h4 className="text-sm font-semibold text-slate-900 mb-2">Payload</h4>
                    <div className="bg-slate-900 text-green-400 p-4 rounded-lg overflow-x-auto">
                      <pre className="text-xs font-mono">
                        {JSON.stringify(log.payload, null, 2)}
                      </pre>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </Layout>
  );
}
