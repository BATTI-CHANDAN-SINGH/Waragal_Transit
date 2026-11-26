import React, { useState, useEffect } from 'react';
import {
  Bus,
  Search,
  Bot,
  Bell,
  Activity,
  MapPin,
  TrendingUp,
  Cpu,
  RefreshCw,
  Send,
  Sparkles,
  ArrowRight,
  SlidersHorizontal,
  X
} from 'lucide-react';

const API_BASE = '/api';

export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [buses, setBuses] = useState([]);
  const [routes, setRoutes] = useState([]);
  const [stops, setStops] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [showNotifications, setShowNotifications] = useState(false);

  // Predictor state
  const [predBusId, setPredBusId] = useState('');
  const [predStopId, setPredStopId] = useState('');
  const [predictionResult, setPredictionResult] = useState(null);
  const [predLoading, setPredLoading] = useState(false);

  // Simulator state
  const [simBusId, setSimBusId] = useState('');
  const [simSteps, setSimSteps] = useState(1);
  const [simPeak, setSimPeak] = useState(false);
  const [simLoading, setSimLoading] = useState(false);
  const [simEvents, setSimEvents] = useState([]);
  const [manualBoarded, setManualBoarded] = useState(5);
  const [manualAlighted, setManualAlighted] = useState(2);
  const [manualStopId, setManualStopId] = useState('');

  // Route Explorer state
  const [selectedRouteId, setSelectedRouteId] = useState('WGL-101');
  const [routeDetail, setRouteDetail] = useState(null);

  // Chat state
  const [chatMessages, setChatMessages] = useState([
    {
      role: 'bot',
      content: 'Hi! Ask about seats, routes, or bus crowding.'
    }
  ]);
  const [chatInput, setChatInput] = useState('');
  const [chatLoading, setChatLoading] = useState(false);

  // Initial Data Fetch
  useEffect(() => {
    fetchBuses();
    fetchRoutes();
    fetchStops();
    fetchNotifications();
    const interval = setInterval(() => {
      fetchBuses();
      fetchNotifications();
    }, 15000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    if (selectedRouteId) {
      fetchRouteDetail(selectedRouteId);
    }
  }, [selectedRouteId]);

  const fetchBuses = async () => {
    try {
      const res = await fetch(`${API_BASE}/buses`);
      if (res.ok) {
        const data = await res.json();
        setBuses(data);
        setPredBusId((current) =>
          data.some((bus) => bus.bus_id === current) ? current : data[0]?.bus_id || ''
        );
        setSimBusId((current) =>
          data.some((bus) => bus.bus_id === current) ? current : data[0]?.bus_id || ''
        );
      }
    } catch (err) {
      console.error('Buses fetch error:', err);
    }
  };

  const fetchRoutes = async () => {
    try {
      const res = await fetch(`${API_BASE}/routes?region=WARANGAL`);
      if (res.ok) setRoutes(await res.json());
    } catch (err) {
      console.error('Routes fetch error:', err);
    }
  };

  const fetchStops = async () => {
    try {
      const res = await fetch(`${API_BASE}/stops?region=WARANGAL`);
      if (res.ok) {
        const data = await res.json();
        setStops(data);
        setPredStopId((current) =>
          data.some((stop) => stop.stop_id === current) ? current : data[0]?.stop_id || ''
        );
        setManualStopId((current) =>
          data.some((stop) => stop.stop_id === current) ? current : data[0]?.stop_id || ''
        );
      }
    } catch (err) {
      console.error('Stops fetch error:', err);
    }
  };

  const fetchNotifications = async () => {
    try {
      const res = await fetch(`${API_BASE}/notifications?limit=10`);
      if (res.ok) setNotifications(await res.json());
    } catch (err) {
      console.error('Notifications fetch error:', err);
    }
  };

  const fetchRouteDetail = async (rid) => {
    try {
      const res = await fetch(`${API_BASE}/routes/${rid}`);
      if (res.ok) setRouteDetail(await res.json());
    } catch (err) {
      console.error('Route detail fetch error:', err);
    }
  };

  const runPrediction = async () => {
    setPredLoading(true);
    try {
      const res = await fetch(`${API_BASE}/buses/${predBusId}/prediction?target_stop_id=${predStopId}`);
      if (res.ok) {
        setPredictionResult(await res.json());
      }
    } catch (err) {
      console.error('Prediction error:', err);
    } finally {
      setPredLoading(false);
    }
  };

  const runSimulation = async () => {
    setSimLoading(true);
    try {
      const res = await fetch(`${API_BASE}/buses/${simBusId}/simulate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ steps: simSteps, peak_hour: simPeak })
      });
      if (res.ok) {
        const data = await res.json();
        setSimEvents((prev) => [...data.events, ...prev]);
        fetchBuses();
        fetchNotifications();
      }
    } catch (err) {
      console.error('Simulation error:', err);
    } finally {
      setSimLoading(false);
    }
  };

  const submitManualEvent = async () => {
    setSimLoading(true);
    try {
      const res = await fetch(`${API_BASE}/buses/${simBusId}/events`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          boarded: parseInt(manualBoarded, 10),
          alighted: parseInt(manualAlighted, 10),
          stop_id: manualStopId,
          is_simulated: true
        })
      });
      if (res.ok) {
        const evt = await res.json();
        setSimEvents((prev) => [evt, ...prev]);
        fetchBuses();
        fetchNotifications();
      } else {
        const errData = await res.json();
        alert(`Error: ${errData.detail || 'Validation failed'}`);
      }
    } catch (err) {
      console.error('Manual event error:', err);
    } finally {
      setSimLoading(false);
    }
  };

  const sendChatMessage = async (msgText) => {
    const textToSend = msgText || chatInput;
    if (!textToSend.trim()) return;

    const userMsg = {
      role: 'user',
      content: textToSend
    };
    setChatMessages((prev) => [...prev, userMsg]);
    setChatInput('');
    setChatLoading(true);

    try {
      const res = await fetch(`${API_BASE}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: textToSend })
      });
      if (res.ok) {
        const data = await res.json();
        const botMsg = {
          role: 'bot',
          content: data.answer
        };
        setChatMessages((prev) => [...prev, botMsg]);
      }
    } catch (err) {
      setChatMessages((prev) => [
        ...prev,
        {
          role: 'bot',
          content: 'Sorry, I could not reach the transit service. Please try again.'
        }
      ]);
    } finally {
      setChatLoading(false);
    }
  };

  // Helper styles for crowding level
  const getCrowdBadgeClass = (level) => {
    switch (level?.toUpperCase()) {
      case 'LOW':
        return 'badge-low';
      case 'MODERATE':
        return 'badge-moderate';
      case 'HIGH':
        return 'badge-high';
      case 'FULL':
        return 'badge-full';
      default:
        return 'badge-low';
    }
  };

  const getProgressBarColor = (ratio) => {
    if (ratio >= 0.95) return 'var(--color-full)';
    if (ratio >= 0.75) return 'var(--color-high)';
    if (ratio >= 0.45) return 'var(--color-moderate)';
    return 'var(--color-low)';
  };

  // Unread notifications count
  const unreadCount = notifications.filter((n) => !n.is_read).length;

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      {/* Top Header */}
      <header className="app-header">
        <div className="header-container">
          <div className="logo-group">
            <div className="logo-icon">
              <Bus size={24} color="#ffffff" />
            </div>
            <div>
              <div className="app-title">Warangal Transit</div>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
            {/* Nav Tabs */}
            <nav className="nav-tabs">
              <button
                className={`nav-tab-btn ${activeTab === 'dashboard' ? 'active' : ''}`}
                onClick={() => setActiveTab('dashboard')}
              >
                <Activity size={16} /> Live buses
              </button>
              <button
                className={`nav-tab-btn ${activeTab === 'predictor' ? 'active' : ''}`}
                onClick={() => setActiveTab('predictor')}
              >
                <TrendingUp size={16} /> Forecast
              </button>
              <button
                className={`nav-tab-btn ${activeTab === 'simulator' ? 'active' : ''}`}
                onClick={() => setActiveTab('simulator')}
              >
                <SlidersHorizontal size={16} /> Simulator
              </button>
              <button
                className={`nav-tab-btn ${activeTab === 'routes' ? 'active' : ''}`}
                onClick={() => setActiveTab('routes')}
              >
                <Search size={16} /> Routes
              </button>
              <button
                className={`nav-tab-btn ${activeTab === 'chat' ? 'active' : ''}`}
                onClick={() => setActiveTab('chat')}
              >
                <Bot size={16} /> Assistant
              </button>
            </nav>

            {/* Notification Bell */}
            <button
              className="btn btn-secondary"
              style={{ position: 'relative', padding: '0.55rem' }}
              onClick={() => setShowNotifications(!showNotifications)}
              title="View In-App Notifications"
            >
              <Bell size={18} />
              {unreadCount > 0 && (
                <span
                  className="glass-panel notification-panel"
                  style={{
                    position: 'absolute',
                    top: '-4px',
                    right: '-4px',
                    background: '#ef4444',
                    color: '#fff',
                    borderRadius: '9999px',
                    fontSize: '0.68rem',
                    fontWeight: 700,
                    padding: '2px 6px',
                    lineHeight: 1
                  }}
                >
                  {unreadCount}
                </span>
              )}
            </button>
          </div>
        </div>
      </header>

      {/* Notifications Drawer */}
      {showNotifications && (
        <div
          style={{
            position: 'fixed',
            top: '70px',
            right: '24px',
            width: '380px',
            maxHeight: '480px',
            zIndex: 50,
            overflowY: 'auto'
          }}
        >
          <div
            style={{
              padding: '1rem',
              borderBottom: '1px solid var(--border-card)',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center'
            }}
          >
            <div style={{ fontWeight: 700, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Bell size={16} color="#38bdf8" /> Alerts
            </div>
            <button
              onClick={() => setShowNotifications(false)}
              style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
            >
              <X size={18} />
            </button>
          </div>
          <div style={{ padding: '0.75rem', display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            {notifications.length === 0 ? (
              <div style={{ color: '#64748b', fontSize: '0.85rem', textAlign: 'center', padding: '1rem' }}>
                No new alerts.
              </div>
            ) : (
              notifications.map((n) => (
                <div
                  key={n.notification_id}
                  style={{
                    background: '#1e293b',
                    padding: '0.75rem',
                    borderRadius: '8px',
                    borderLeft: `4px solid ${n.severity === 'ALERT' ? '#ef4444' : '#f59e0b'}`
                  }}
                >
                  <div style={{ fontSize: '0.85rem', fontWeight: 600 }}>{n.title}</div>
                  <div style={{ fontSize: '0.78rem', color: '#94a3b8', marginTop: '0.2rem' }}>{n.message}</div>
                  <div style={{ fontSize: '0.68rem', color: '#64748b', marginTop: '0.35rem' }}>
                    {new Date(n.created_at).toLocaleTimeString()}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Main Content Area */}
      <main className="main-content">
        {/* TAB 1: DASHBOARD */}
        {activeTab === 'dashboard' && (
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
              <div>
                <h2 style={{ fontSize: '1.35rem', fontWeight: 700 }}>Live buses</h2>
              </div>
              <button className="btn btn-secondary" onClick={() => { fetchBuses(); fetchNotifications(); }}>
                <RefreshCw size={14} /> Refresh
              </button>
            </div>

            <div className="bus-grid">
              {buses.length === 0 ? (
                <p className="empty-state">No buses available right now.</p>
              ) : buses.map((bus) => {
                const ratio = bus.current_occupancy / Math.max(1, bus.capacity);
                const percent = Math.min(100, Math.round(ratio * 100));
                return (
                  <div key={bus.bus_id} className="bus-card">
                    <div className="bus-card-top">
                      <div>
                        <div className="bus-id-tag">{bus.bus_id}</div>
                        <div className="bus-route-name">Route {bus.route_id}</div>
                      </div>
                      <span className={`badge ${getCrowdBadgeClass(bus.crowding_level)}`}>
                        {bus.crowding_level}
                      </span>
                    </div>

                    <div style={{ fontSize: '0.82rem', color: '#94a3b8', margin: '0.4rem 0' }}>
                      <MapPin size={13} /> {bus.last_stop_name || bus.last_stop_id}
                    </div>

                    {/* Progress Bar */}
                    <div className="progress-bar-wrap">
                      <div className="progress-header">
                        <span>{bus.current_occupancy} of {bus.capacity} passengers</span>
                        <span style={{ fontWeight: 700, color: '#38bdf8' }}>{bus.available_seats} seats free</span>
                      </div>
                      <div className="progress-track">
                        <div
                          className="progress-fill"
                          style={{
                            width: `${percent}%`,
                            backgroundColor: getProgressBarColor(ratio)
                          }}
                        />
                      </div>
                    </div>

                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '1rem' }}>
                      <div style={{ display: 'flex', gap: '0.5rem' }}>
                        <button
                          className="btn btn-secondary"
                          style={{ fontSize: '0.75rem', padding: '0.35rem 0.65rem' }}
                          onClick={() => {
                            setPredBusId(bus.bus_id);
                            setActiveTab('predictor');
                          }}
                        >
                          Forecast <ArrowRight size={12} />
                        </button>
                        <button
                          className="btn btn-primary"
                          style={{ fontSize: '0.75rem', padding: '0.35rem 0.65rem' }}
                          onClick={() => {
                            setSimBusId(bus.bus_id);
                            setActiveTab('simulator');
                          }}
                        >
                          Simulate
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* TAB 2: ML OCCUPANCY PREDICTOR */}
        {activeTab === 'predictor' && (
          <div style={{ maxWidth: '850px', margin: '0 auto' }}>
            <div className="glass-panel" style={{ padding: '1.75rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1.25rem' }}>
                <Cpu size={28} color="#38bdf8" />
                <div>
                  <h2 style={{ fontSize: '1.35rem', fontWeight: 700 }}>Seat forecast</h2>
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1.5rem' }}>
                <div>
                  <label style={{ fontSize: '0.82rem', fontWeight: 600, display: 'block', marginBottom: '0.4rem' }}>
                    Bus
                  </label>
                  <select
                    className="chat-input"
                    style={{ width: '100%', padding: '0.65rem' }}
                    value={predBusId}
                    disabled={buses.length === 0}
                    onChange={(e) => setPredBusId(e.target.value)}
                  >
                      <option value="" disabled>{buses.length ? 'Select a bus' : 'No buses available'}</option>
                      {buses.map((b) => (
                      <option key={b.bus_id} value={b.bus_id}>
                        {b.bus_id} · Route {b.route_id}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label style={{ fontSize: '0.82rem', fontWeight: 600, display: 'block', marginBottom: '0.4rem' }}>
                    Boarding stop
                  </label>
                  <select
                    className="chat-input"
                    style={{ width: '100%', padding: '0.65rem' }}
                    value={predStopId}
                    disabled={stops.length === 0}
                    onChange={(e) => setPredStopId(e.target.value)}
                  >
                    <option value="" disabled>{stops.length ? 'Select a stop' : 'No stops available'}</option>
                    {stops.map((s) => (
                      <option key={s.stop_id} value={s.stop_id}>
                        {s.stop_name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <button
                className="btn btn-primary"
                style={{ width: '100%', padding: '0.85rem' }}
                onClick={runPrediction}
                disabled={predLoading || !buses.some((bus) => bus.bus_id === predBusId) || !stops.some((stop) => stop.stop_id === predStopId)}
              >
                {predLoading ? <RefreshCw size={16} className="animate-spin" /> : <Sparkles size={16} />}
                Get forecast
              </button>

              {predictionResult && (
                <div
                  style={{
                    marginTop: '1.75rem',
                    background: '#0f172a',
                    border: '1px solid #334155',
                    borderRadius: '12px',
                    padding: '1.5rem'
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
                    <div>
                      <div style={{ fontSize: '1.1rem', fontWeight: 700 }}>
                        Forecast for {predictionResult.target_stop_name}
                      </div>
                      <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>Bus {predictionResult.bus_id}</div>
                    </div>
                    <span className={`badge ${getCrowdBadgeClass(predictionResult.predicted_crowding_level)}`}>
                      {predictionResult.predicted_crowding_level}
                    </span>
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1rem', margin: '1rem 0' }}>
                    <div style={{ background: '#1e293b', padding: '1rem', borderRadius: '8px', textAlign: 'center' }}>
                      <div style={{ fontSize: '0.78rem', color: '#94a3b8' }}>Passengers</div>
                      <div style={{ fontSize: '1.6rem', fontWeight: 700, color: '#f8fafc' }}>
                        {predictionResult.predicted_occupancy}
                      </div>
                    </div>

                    <div style={{ background: '#1e293b', padding: '1rem', borderRadius: '8px', textAlign: 'center' }}>
                      <div style={{ fontSize: '0.78rem', color: '#94a3b8' }}>Seats free</div>
                      <div style={{ fontSize: '1.6rem', fontWeight: 700, color: '#38bdf8' }}>
                        {predictionResult.predicted_available_seats}
                      </div>
                    </div>

                    <div style={{ background: '#1e293b', padding: '1rem', borderRadius: '8px', textAlign: 'center' }}>
                      <div style={{ fontSize: '0.78rem', color: '#94a3b8' }}>Confidence</div>
                      <div style={{ fontSize: '1.6rem', fontWeight: 700, color: '#34d399' }}>
                        {Math.round(predictionResult.confidence_score * 100)}%
                      </div>
                    </div>
                  </div>

                </div>
              )}
            </div>
          </div>
        )}

        {/* TAB 3: TICKET MACHINE SIMULATOR */}
        {activeTab === 'simulator' && (
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
            {/* Control Panel */}
            <div className="glass-panel" style={{ padding: '1.5rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1.25rem' }}>
                <SlidersHorizontal size={24} color="#38bdf8" />
                <h2 style={{ fontSize: '1.25rem', fontWeight: 700 }}>Bus simulator</h2>
              </div>

              <div style={{ marginBottom: '1rem' }}>
                <label style={{ fontSize: '0.82rem', fontWeight: 600, display: 'block', marginBottom: '0.35rem' }}>
                  Bus
                </label>
                <select
                  className="chat-input"
                  style={{ width: '100%', padding: '0.65rem' }}
                  value={simBusId}
                  disabled={buses.length === 0}
                  onChange={(e) => setSimBusId(e.target.value)}
                >
                <option value="" disabled>{buses.length ? 'Select a bus' : 'No buses available'}</option>
                {buses.map((b) => (
                    <option key={b.bus_id} value={b.bus_id}>
                      {b.bus_id}
                    </option>
                  ))}
                </select>
              </div>

              {/* Mode A: Auto Commuter Stream Simulation */}
              <div style={{ background: '#1e293b', padding: '1rem', borderRadius: '10px', marginBottom: '1.25rem' }}>
                <div style={{ fontSize: '0.9rem', fontWeight: 600, marginBottom: '0.65rem' }}>
                  Advance along route
                </div>
                <div style={{ display: 'flex', gap: '1rem', alignItems: 'center', marginBottom: '0.85rem' }}>
                  <div>
                    <label style={{ fontSize: '0.78rem', color: '#94a3b8', display: 'block' }}>Stops</label>
                    <input
                      type="number"
                      min="1"
                      max="5"
                      value={simSteps}
                      onChange={(e) => setSimSteps(parseInt(e.target.value, 10))}
                      className="chat-input"
                      style={{ width: '80px', marginTop: '0.2rem' }}
                    />
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', marginTop: '1.2rem' }}>
                    <input
                      type="checkbox"
                      id="peakCheck"
                      checked={simPeak}
                      onChange={(e) => setSimPeak(e.target.checked)}
                    />
                    <label htmlFor="peakCheck" style={{ fontSize: '0.82rem', cursor: 'pointer' }}>
                      Peak-hour traffic
                    </label>
                  </div>
                </div>
                <button
                  className="btn btn-primary"
                  style={{ width: '100%' }}
                  onClick={runSimulation}
                  disabled={simLoading || !buses.some((bus) => bus.bus_id === simBusId)}
                >
                  {simLoading ? 'Updating...' : 'Advance bus'}
                </button>
              </div>

              {/* Mode B: Manual Stop Transition */}
              <div style={{ background: '#1e293b', padding: '1rem', borderRadius: '10px' }}>
                <div style={{ fontSize: '0.9rem', fontWeight: 600, marginBottom: '0.65rem' }}>
                  Record passenger count
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem', marginBottom: '0.75rem' }}>
                  <div>
                    <label style={{ fontSize: '0.78rem', color: '#94a3b8' }}>Boarded</label>
                    <input
                      type="number"
                      min="0"
                      value={manualBoarded}
                      onChange={(e) => setManualBoarded(e.target.value)}
                      className="chat-input"
                      style={{ width: '100%', marginTop: '0.2rem' }}
                    />
                  </div>
                  <div>
                    <label style={{ fontSize: '0.78rem', color: '#94a3b8' }}>Alighted</label>
                    <input
                      type="number"
                      min="0"
                      value={manualAlighted}
                      onChange={(e) => setManualAlighted(e.target.value)}
                      className="chat-input"
                      style={{ width: '100%', marginTop: '0.2rem' }}
                    />
                  </div>
                </div>

                <div style={{ marginBottom: '0.85rem' }}>
                  <label style={{ fontSize: '0.78rem', color: '#94a3b8' }}>Stop</label>
                  <select
                    className="chat-input"
                    style={{ width: '100%', marginTop: '0.2rem', padding: '0.5rem' }}
                    value={manualStopId}
                    disabled={stops.length === 0}
                    onChange={(e) => setManualStopId(e.target.value)}
                  >
                    <option value="" disabled>{stops.length ? 'Select a stop' : 'No stops available'}</option>
                    {stops.map((s) => (
                      <option key={s.stop_id} value={s.stop_id}>
                        {s.stop_name}
                      </option>
                    ))}
                  </select>
                </div>

                <button
                  className="btn btn-secondary"
                  style={{ width: '100%' }}
                  onClick={submitManualEvent}
                  disabled={simLoading || !buses.some((bus) => bus.bus_id === simBusId) || !stops.some((stop) => stop.stop_id === manualStopId)}
                >
                  Save count
                </button>
              </div>
            </div>

            {/* Live Event Ledger */}
            <div className="glass-panel" style={{ padding: '1.5rem', display: 'flex', flexDirection: 'column' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
                <h3 style={{ fontSize: '1.1rem', fontWeight: 700 }}>Recent updates</h3>
              </div>

              <div style={{ flex: 1, overflowY: 'auto', maxHeight: '520px' }}>
                {simEvents.length === 0 ? (
                  <div style={{ textAlign: 'center', color: '#64748b', padding: '3rem 1rem' }}>
                    No updates yet.
                  </div>
                ) : (
                  simEvents.map((evt, idx) => (
                    <div
                      key={evt.event_id || idx}
                      style={{
                        background: '#0f172a',
                        border: '1px solid #1e293b',
                        borderRadius: '8px',
                        padding: '0.85rem',
                        marginBottom: '0.65rem'
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.82rem' }}>
                        <span style={{ fontWeight: 700, color: '#38bdf8' }}>{evt.bus_id}</span>
                        <span style={{ color: '#64748b' }}>{new Date(evt.timestamp).toLocaleTimeString()}</span>
                      </div>
                      <div style={{ fontSize: '0.8rem', color: '#f8fafc', marginTop: '0.2rem' }}>
                        {evt.stop_name || evt.stop_id}
                      </div>
                      <div style={{ display: 'flex', gap: '0.85rem', marginTop: '0.4rem', fontSize: '0.78rem' }}>
                        <span style={{ color: '#34d399' }}>+{evt.boarded} boarded</span>
                        <span style={{ color: '#f87171' }}>-{evt.alighted} alighted</span>
                        <span style={{ color: '#94a3b8' }}>
                          {evt.occupancy_after} onboard · {evt.available_seats} seats free
                        </span>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        )}

        {/* TAB 4: ROUTES & STOPS */}
        {activeTab === 'routes' && (
          <div>
            <div style={{ display: 'grid', gridTemplateColumns: '320px 1fr', gap: '1.5rem' }}>
              {/* Route List */}
              <div className="glass-panel" style={{ padding: '1.25rem' }}>
                <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '0.85rem' }}>Routes</h3>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                  {routes.map((r) => (
                    <div
                      key={r.route_id}
                      onClick={() => setSelectedRouteId(r.route_id)}
                      style={{
                        padding: '0.85rem',
                        borderRadius: '8px',
                        cursor: 'pointer',
                        background: selectedRouteId === r.route_id ? '#1e293b' : '#0f172a',
                        border: selectedRouteId === r.route_id ? '1px solid #3b82f6' : '1px solid #1e293b',
                        transition: 'all 0.2s'
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span style={{ fontWeight: 700, color: '#38bdf8' }}>Route {r.route_short_name}</span>
                      </div>
                      <div style={{ fontSize: '0.78rem', color: '#94a3b8', marginTop: '0.35rem' }}>
                        {r.route_long_name}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Route Detail & Stop Sequence */}
              <div className="glass-panel" style={{ padding: '1.5rem' }}>
                {routeDetail ? (
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '1.25rem' }}>
                      <div>
                        <h2 style={{ fontSize: '1.3rem', fontWeight: 700 }}>
                          Route {routeDetail.route_short_name}: {routeDetail.route_long_name}
                        </h2>
                      </div>
                    </div>

                    <h4 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '0.75rem', color: '#38bdf8' }}>
                      Stops
                    </h4>

                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                      {routeDetail.stops.map((st, idx) => (
                        <div
                          key={st.stop_id}
                          style={{
                            display: 'flex',
                            alignItems: 'center',
                            gap: '1rem',
                            background: '#0f172a',
                            padding: '0.75rem 1rem',
                            borderRadius: '8px',
                            border: '1px solid #38bdf8'
                          }}
                        >
                          <div
                            style={{
                              width: '28px',
                              height: '28px',
                              borderRadius: '9999px',
                              background: '#38bdf8',
                              border: '1px solid #38bdf8',
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'center',
                              fontSize: '0.75rem',
                              fontWeight: 700
                            }}
                          >
                            {idx + 1}
                          </div>
                          <div style={{ flex: 1 }}>
                            <div style={{ fontWeight: 600, fontSize: '0.88rem' }}>{st.stop_name}</div>
                            <div style={{ fontSize: '0.75rem', color: '#38bdf8' }}>
                            </div>
                          </div>
                          <button
                            className="btn btn-secondary"
                            style={{ fontSize: '0.72rem', padding: '0.25rem 0.5rem' }}
                            onClick={() => {
                              setPredStopId(st.stop_id);
                              setActiveTab('predictor');
                            }}
                          >
                            Predict at Stop
                          </button>
                        </div>
                      ))}
                    </div>
                  </div>
                ) : (
                  <div style={{ textAlign: 'center', padding: '3rem', color: '#64748b' }}>
                    Choose a route to see its stops.
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* TAB 5: AI CHATBOT ASSISTANT */}
        {activeTab === 'chat' && (
          <div style={{ maxWidth: '900px', margin: '0 auto' }}>
            <div className="chat-window">
              <div
                style={{
                  padding: '1rem 1.25rem',
                  borderBottom: '1px solid var(--border-card)',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  background: '#0f172a'
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
                  <Bot size={22} color="#38bdf8" />
                  <div>
                    <div style={{ fontSize: '1rem', fontWeight: 700 }}>Transit assistant</div>
                  </div>
                </div>
              </div>

              {/* Chat Messages */}
              <div className="chat-messages">
                {chatMessages.map((msg, index) => (
                  <div
                    key={index}
                    className={`chat-bubble ${msg.role === 'user' ? 'chat-user' : 'chat-bot'}`}
                  >
                    <div style={{ whiteSpace: 'pre-wrap' }}>{msg.content}</div>
                  </div>
                ))}
                {chatLoading && (
                  <div className="chat-bubble chat-bot" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <RefreshCw size={14} className="animate-spin" /> Thinking…
                  </div>
                )}
              </div>

              {/* Suggested Questions */}
              <div
                style={{
                  padding: '0.65rem 1.25rem',
                  borderTop: '1px solid #1e293b',
                  background: '#0b0f19',
                  display: 'flex',
                  gap: '0.5rem',
                  overflowX: 'auto'
                }}
              >
                <button
                  className="pill-query"
                  onClick={() => sendChatMessage("Will I get a seat on bus TS03-Z-101?")}
                >
                  Seat on TS03-Z-101?
                </button>
                <button
                  className="pill-query"
                  onClick={() => sendChatMessage("What is the predicted occupancy at Hanamkonda Bus Station?")}
                >
                  Predict occupancy at Hanamkonda
                </button>
                <button
                  className="pill-query"
                  onClick={() => sendChatMessage("Which bus has better seat availability?")}
                >
                  Which bus has better seats?
                </button>
                <button
                  className="pill-query"
                  onClick={() => sendChatMessage("What is the schedule for route WGL-101?")}
                >
                  Route 101 schedule
                </button>
              </div>

              {/* Input Bar */}
              <form
                className="chat-input-bar"
                onSubmit={(e) => {
                  e.preventDefault();
                  sendChatMessage();
                }}
              >
                <input
                  type="text"
                  placeholder="Ask about seats or routes"
                  className="chat-input"
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                />
                <button type="submit" className="btn btn-primary" disabled={chatLoading || !chatInput.trim()}>
                  <Send size={16} />
                </button>
              </form>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
