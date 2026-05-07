'use client';

import { useState, useEffect } from 'react';
import { 
  Activity, 
  Terminal, 
  LayoutDashboard, 
  Search, 
  Ticket, 
  Database, 
  Settings, 
  CheckCircle2, 
  Clock, 
  Play,
  Share2,
  ChevronRight,
  Code
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

export default function Home() {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [isCrawling, setIsCrawling] = useState(false);
  const [discoveryUrl, setDiscoveryUrl] = useState('');
  const [discoveryResult, setDiscoveryResult] = useState<any>(null);
  const [logs, setLogs] = useState([
    { id: '1', message: 'A-TCG Engine Initialized v4.0', time: '10:00 AM', status: 'info' },
    { id: '2', message: 'Python Backend Connected (FastAPI)', time: '10:05 AM', status: 'success' },
    { id: '3', message: 'Scrapling Engine: Ready', time: '10:10 AM', status: 'info' },
  ]);

  useEffect(() => {
    const checkHealth = async () => {
      try {
        const res = await fetch('/api/py/health');
        if (!res.ok) {
          const text = await res.text();
          throw new Error(`HTTP ${res.status}: ${text.slice(0, 100)}`);
        }
        const data = await res.json();
        setLogs(prev => [...prev, { 
          id: 'health-' + Date.now(), 
          message: `Backend Health: ${data.status || 'OK'} (Scrapling: ${data.scrapling ? 'YES' : 'NO'}, Crawl4AI: ${data.crawl4ai ? 'YES' : 'NO'})`, 
          time: new Date().toLocaleTimeString(), 
          status: 'success' 
        }]);
      } catch (err) {
        setLogs(prev => [...prev, { 
          id: 'health-err-' + Date.now(), 
          message: `Backend Health Check Failed: ${err instanceof Error ? err.message : String(err)}`, 
          time: new Date().toLocaleTimeString(), 
          status: 'error' 
        }]);
      }
    };
    checkHealth();
  }, []);

  const handleDiscover = async () => {
    if (!discoveryUrl) return;
    setIsCrawling(true);
    setDiscoveryResult(null);
    const timestamp = new Date().toLocaleTimeString();
    
    setLogs(prev => [...prev, { 
      id: Date.now().toString(), 
      message: `Initiating Discovery Suite: ${discoveryUrl}`, 
      time: timestamp, 
      status: 'info' 
    }]);

    try {
      // Use absolute URL for EventSource to avoid proxy ambiguities
      const streamUrl = new URL('/api/py/discover/stream', window.location.origin);
      streamUrl.searchParams.set('url', discoveryUrl);
      streamUrl.searchParams.set('max_pages', '5');
      
      const eventSource = new EventSource(streamUrl.toString());
      
      eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);
        const time = new Date().toLocaleTimeString();

        switch (data.event) {
          case 'info':
            setLogs(prev => [...prev, { id: 'stream-' + Date.now(), message: data.message, time, status: 'info' }]);
            break;
          case 'fetching':
            setLogs(prev => [...prev, { id: 'stream-' + Date.now(), message: `Fetching [${data.index}]: ${data.url}`, time, status: 'info' }]);
            break;
          case 'success':
            setLogs(prev => [...prev, { 
              id: 'stream-' + Date.now(), 
              message: `Success: ${data.title} - Found ${data.inputs_count} inputs, ${data.buttons_count} buttons [${data.method}]`, 
              time, 
              status: 'success' 
            }]);
            // If it's the first result, set it to the preview
            if (!discoveryResult) {
               // We can fetch full details for the first page separately if we want, 
               // but for now, let's just log it.
            }
            break;
          case 'error':
            setLogs(prev => [...prev, { id: 'stream-' + Date.now(), message: `Error at ${data.url}: ${data.message}`, time, status: 'error' }]);
            break;
          case 'done':
            setLogs(prev => [...prev, { id: 'stream-' + Date.now(), message: `Discovery Suite Complete. Total pages: ${data.visited_total}`, time, status: 'success' }]);
            eventSource.close();
            setIsCrawling(false);
            // Optionally trigger a final "full" discovery for the main URL to get the full UI preview
            fetchFullDiscovery(discoveryUrl);
            break;
        }
      };

      eventSource.onerror = (err) => {
        console.error("SSE Error:", err);
        setLogs(prev => [...prev, { id: 'stream-err-' + Date.now(), message: 'Stream connection lost. Reconnecting or finished.', time: new Date().toLocaleTimeString(), status: 'error' }]);
        eventSource.close();
        setIsCrawling(false);
      };

    } catch (error) {
      setLogs(prev => [...prev, { id: Date.now().toString(), message: `Network Error: ${error instanceof Error ? error.message : String(error)}`, time: new Date().toLocaleTimeString(), status: 'error' }]);
      setIsCrawling(false);
    }
  };

  const fetchFullDiscovery = async (url: string) => {
    try {
      const response = await fetch('/api/py/discover', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url }),
      });
      const data = await response.json();
      if (response.ok && !data.error) {
        setDiscoveryResult(data);
      }
    } catch (e) {
      console.error("Full discovery failed", e);
    }
  };

  const metrics = [
    { label: 'Active Projects', value: '4', icon: LayoutDashboard },
    { label: 'Test Cases Generated', value: '1,280', icon: Ticket },
    { label: 'Avg. Accuracy', value: '98.5%', icon: CheckCircle2 },
    { label: 'Discovery Coverage', value: '84%', icon: Search },
  ];

  return (
    <div className="flex h-screen bg-brand-bg font-sans overflow-hidden">
      {/* Sidebar */}
      <aside className="w-64 border-r border-zinc-800 bg-zinc-950 flex flex-col">
        <div className="p-6 flex items-center gap-3">
          <div className="w-8 h-8 bg-brand-primary rounded flex items-center justify-center">
            <Terminal className="w-5 h-5 text-black" />
          </div>
          <span className="font-bold text-lg tracking-tight">A-TCG <span className="text-brand-primary text-xs ml-1">CRAWL4AI CORE</span></span>
        </div>

        <nav className="flex-1 px-4 space-y-1 mt-4">
          {['dashboard', 'discovery', 'tickets', 'knowledge', 'settings'].map((id) => (
            <button
              key={id}
              onClick={() => setActiveTab(id)}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all ${
                activeTab === id ? 'bg-brand-primary/10 text-brand-primary' : 'text-zinc-500 hover:text-zinc-200 hover:bg-zinc-900'
              }`}
            >
              <LayoutDashboard className="w-4 h-4" />
              <span className="capitalize">{id}</span>
            </button>
          ))}
        </nav>
      </aside>

      {/* Main */}
      <main className="flex-1 overflow-y-auto bg-zinc-950/20">
        <header className="h-20 border-b border-zinc-800 flex items-center justify-between px-8 bg-brand-bg/50 backdrop-blur-md sticky top-0 z-10">
          <div>
            <h1 className="text-xl font-bold capitalize text-zinc-100">{activeTab}</h1>
            <p className="text-[10px] text-zinc-500 font-mono">FRAMEWORK_VERSION: 4.0.2 / NEXT_APP_ROUTER</p>
          </div>
          <button className="flex items-center gap-2 bg-zinc-100 text-black px-4 py-2 rounded-lg text-sm font-bold hover:bg-white transition-all active:scale-95">
            <Play className="w-4 h-4 fill-current" />
            COMPILE SUITE
          </button>
        </header>

        <div className="p-8 space-y-8 max-w-7xl mx-auto">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {metrics.map((metric) => (
              <div key={metric.label} className="dashboard-card">
                <div className="p-2 bg-zinc-800/50 rounded-lg text-zinc-400 w-fit mb-4">
                  <metric.icon className="w-5 h-5" />
                </div>
                <div className="text-2xl font-bold text-zinc-100">{metric.value}</div>
                <div className="text-[10px] text-zinc-500 uppercase tracking-wider font-mono">{metric.label}</div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            <div className="lg:col-span-2 space-y-8">
              <section className="dashboard-card">
                <div className="flex items-center gap-3 mb-6">
                  <Activity className="w-5 h-5 text-brand-primary" />
                  <h2 className="font-bold text-lg">Discovery Engine (Crawl4AI)</h2>
                </div>
                
                <div className="space-y-4">
                  <div className="space-y-1.5">
                    <label className="text-[10px] uppercase font-bold text-zinc-500 ml-1">Target Application URL</label>
                    <div className="flex gap-2">
                      <input 
                        value={discoveryUrl}
                        onChange={(e) => setDiscoveryUrl(e.target.value)}
                        placeholder="https://testapp.com" 
                        className="flex-1 bg-zinc-950 border border-zinc-800 rounded-lg px-4 py-2 text-sm focus:ring-1 focus:ring-brand-primary outline-none"
                      />
                      <button 
                        onClick={handleDiscover}
                        disabled={isCrawling}
                        className={`px-4 py-2 rounded-lg text-sm font-bold flex items-center gap-2 border transition-all ${
                          isCrawling ? 'bg-orange-500/10 border-orange-500/50 text-orange-500' : 'bg-brand-primary/10 border-brand-primary/50 text-brand-primary hover:bg-brand-primary/20'
                        }`}
                      >
                        {isCrawling ? <><Clock className="w-4 h-4 animate-spin"/> SCRAPING...</> : <><Search className="w-4 h-4"/> INITIATE</>}
                      </button>
                    </div>
                  </div>

                  {discoveryResult && (
                    <motion.div 
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      className="mt-6 p-4 bg-zinc-950 rounded-lg border border-zinc-800"
                    >
                      <h3 className="text-sm font-bold text-brand-primary mb-2">Results for: {discoveryResult.title}</h3>
                      <div className="grid grid-cols-2 gap-4">
                        <div className="text-[10px] text-zinc-400">
                          <p className="font-bold text-zinc-300 mb-1">INPUTS DETECTED</p>
                          {discoveryResult.inputs.map((i: any, idx: number) => (
                            <div key={idx}>• {i.type} (ID: {i.id || 'none'})</div>
                          ))}
                        </div>
                        <div className="text-[10px] text-zinc-400">
                          <p className="font-bold text-zinc-300 mb-1">BUTTONS FOUND</p>
                          {discoveryResult.buttons.map((b: any, idx: number) => (
                            <div key={idx}>• {b.text}</div>
                          ))}
                        </div>
                      </div>
                    </motion.div>
                  )}
                </div>
              </section>

              <section className="dashboard-card font-mono text-[10px]">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="font-bold text-lg font-sans">Active Test Runner</h2>
                  <Code className="w-4 h-4 text-zinc-500" />
                </div>
                <div className="space-y-1 text-zinc-500">
                  <p className="text-zinc-300 underline underline-offset-4 mb-2">RUNNING TEST CASE: T-502_AUTH_BYPASS_PROTECTION</p>
                  <p>{">"} INITIALIZING BROWSER CONTEXT...</p>
                  <p className="text-brand-primary">{">"} [SCRA_LOG] FETCHING SELECTORS VIA STEALTH_ENGINE</p>
                  <p>{">"} [AI_INVARIANT] CHECKING FOR MODAL OVERLAYS...</p>
                </div>
              </section>
            </div>

            <div className="space-y-8">
              <section className="dashboard-card h-[600px] flex flex-col">
                <div className="flex items-center justify-between mb-6">
                  <div className="flex items-center gap-3">
                    <Activity className="w-5 h-5 text-brand-primary" />
                    <h2 className="font-bold text-lg">System Audit Feed</h2>
                  </div>
                  <button 
                    onClick={() => setLogs([])}
                    className="text-[10px] text-zinc-500 hover:text-zinc-200 transition-colors uppercase font-bold"
                  >
                    Clear Logs
                  </button>
                </div>
                <div className="flex-1 overflow-y-auto space-y-4 font-mono text-[10px] scrollbar-hide pr-2">
                  <AnimatePresence initial={false}>
                    {logs.slice().reverse().map((log) => (
                      <motion.div 
                        key={log.id} 
                        initial={{ opacity: 0, x: -10 }}
                        animate={{ opacity: 1, x: 0 }}
                        className="flex gap-3 leading-relaxed border-b border-zinc-900/50 pb-2"
                      >
                        <span className="text-zinc-600 shrink-0 font-bold">[{log.time}]</span>
                        <span className={`${
                          log.status === 'success' ? 'text-brand-primary' :
                          log.status === 'error' ? 'text-red-400 font-bold' :
                          log.status === 'info' ? 'text-blue-400' :
                          'text-zinc-400'
                        }`}>
                          {log.message}
                        </span>
                      </motion.div>
                    ))}
                  </AnimatePresence>
                </div>
              </section>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
