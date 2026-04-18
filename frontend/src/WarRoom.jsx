import React, { useState, useEffect, useRef } from 'react';
import Grid from './Grid';
import ScorePanel from './ScorePanel';
import EventLog from './EventLog';

const API_BASE = ''; // Use empty for same-origin or localhost in Docker, or configure proxy in vite
const POLL_INTERVAL = 800;

function WarRoom() {
  const [taskId, setTaskId] = useState('single_incident');
  const [episodeId, setEpisodeId] = useState(null);
  const [obs, setObs] = useState(null);
  const [logs, setLogs] = useState([]);
  const [history, setHistory] = useState([]);
  const [scoreData, setScoreData] = useState(null);
  const [isAutoPlaying, setIsAutoPlaying] = useState(false);
  const [tasks, setTasks] = useState([]);
  
  const playRef = useRef(isAutoPlaying);
  playRef.current = isAutoPlaying;

  useEffect(() => {
    fetch(`${API_BASE}/tasks`)
      .then(r => r.json())
      .then(data => {
         if (data && data.length > 0) setTasks(data);
         else setTasks([{id: 'single_incident'}]); // fallback
      })
      .catch((e) => {
         setTasks([
           {id: 'single_incident'}, {id: 'cascade'}, {id: 'mass_casualty'}
         ]);
      });
  }, []);

  const handleReset = async () => {
    setIsAutoPlaying(false);
    try {
      const r = await fetch(`${API_BASE}/reset`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ task_id: taskId, seed: 42 })
      });
      const data = await r.json();
      setEpisodeId(data.episode_id);
      setObs(data.observation);
      setHistory([{ step: 0, score: 0 }]);
      setScoreData({ score: 0, breakdown: { survival: 0, clearance: 0, efficiency: 0, coordination: 0 }});
      fetchLogs(data.episode_id);
    } catch(e) {
      console.error(e);
    }
  };

  const fetchLogs = async (eid) => {
    try {
       const r = await fetch(`${API_BASE}/logs/${eid}`);
       const d = await r.json();
       if (d.logs) setLogs(d.logs);
    } catch(e) {}
  };

  const fetchScore = async (eid, step) => {
    try {
       const r = await fetch(`${API_BASE}/score/${eid}`);
       const d = await r.json();
       setScoreData(d);
       setHistory(prev => {
          const np = [...prev];
          if(np.length > 0 && np[np.length-1].step === step) return prev; // avoid duplicate
          return [...prev, { step, score: d.score }];
       });
    } catch(e) {}
  };

  const executeHeuristic = async () => {
     setIsAutoPlaying(false);
     try {
       const r = await fetch(`${API_BASE}/run_heuristic`, {
         method: 'POST',
         headers: { 'Content-Type': 'application/json' },
         body: JSON.stringify({ task_id: taskId, seed: 42 })
       });
       const data = await r.json();
       // In a full implementation we'd animate this, but for now just show final result
       if (data.logs) {
           setLogs(data.logs);
       }
       alert(`Heuristic finished Score: ${data.score}`);
     } catch (e) {
        console.error(e);
     }
  };

  const stepLLM = async () => {
     if(!episodeId) return false;
     try {
       // 1. Ask LLM
       const r = await fetch(`${API_BASE}/get_llm_action`, {
         method: 'POST',
         headers: { 'Content-Type': 'application/json' },
         body: JSON.stringify({ episode_id: episodeId })
       });
       const actionData = await r.json();
       
       // 2. Step
       const r2 = await fetch(`${API_BASE}/step`, {
         method: 'POST',
         headers: { 'Content-Type': 'application/json' },
         body: JSON.stringify({ episode_id: episodeId, action: actionData.action })
       });
       const data = await r2.json();
       
       setObs(data.observation);
       await fetchLogs(episodeId);
       await fetchScore(episodeId, data.observation.step);

       if (data.done) {
          setIsAutoPlaying(false);
          return false;
       }
       return true;
     } catch (e) {
        console.error(e);
        setIsAutoPlaying(false);
        return false;
     }
  };

  useEffect(() => {
    let t;
    const loop = async () => {
      if (!playRef.current) return;
      const keepGoing = await stepLLM();
      if (keepGoing && playRef.current) {
         t = setTimeout(loop, POLL_INTERVAL);
      }
    };
    if (isAutoPlaying) {
      loop();
    }
    return () => clearTimeout(t);
  }, [isAutoPlaying]);

  return (
    <div style={{
      display: 'flex', flexDirection: 'column', height: '100%', gap: '16px'
    }}>
      {/* TOP BAR */}
      <div style={{
        background: '#1a1a2e', border: '1px solid #333', borderRadius: '8px',
        padding: '16px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px'
      }}>
        <div style={{ display: 'flex', gap: '16px', alignItems: 'center' }}>
           <h1 style={{ margin: 0, fontSize: '20px', color: '#e63946' }}>DisasterOps</h1>
           <select style={{ background: '#333', color: '#fff', padding: '6px', borderRadius: '4px', border: 'none' }}
                   value={taskId} onChange={e => setTaskId(e.target.value)}>
             {tasks.map(t => <option key={t.id} value={t.id}>{t.id}</option>)}
           </select>
        </div>
        <div style={{ display: 'flex', gap: '16px', alignItems: 'center', fontSize: '14px' }}>
           <span>Budget: <strong style={{color: '#2a9d8f'}}>${obs?.budget?.toFixed(0) || 0}</strong></span>
           <span>Step: {obs?.step || 0}</span>
        </div>
        <div style={{ display: 'flex', gap: '8px' }}>
           <button style={btnStyle('#4a90e2')} onClick={() => setIsAutoPlaying(true)} disabled={isAutoPlaying || !episodeId}>Run LLM</button>
           <button style={btnStyle('#2a9d8f')} onClick={executeHeuristic} disabled={isAutoPlaying}>Run Heuristic</button>
           <button style={btnStyle('#333')} onClick={handleReset}>Reset</button>
        </div>
      </div>

      <div style={{
        display: 'grid', gridTemplateColumns: 'minmax(480px, auto) 1fr', gap: '16px',
        flex: 1
      }}>
        {/* LEFT COMP: GRID */}
        <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'flex-start', background: '#1a1a2e', border: '1px solid #333', borderRadius: '8px', padding: '16px' }}>
            <Grid gridData={obs?.grid} fogOfWarData={obs?.fog_of_war} />
        </div>
        
        {/* RIGHT COMP: SCORE + LOG */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
           <ScorePanel scoreData={scoreData} history={history} />
           <EventLog logs={logs} />
        </div>
      </div>
    </div>
  );
}

const btnStyle = (bg) => ({
  background: bg,
  color: '#fff',
  border: 'none',
  padding: '8px 16px',
  borderRadius: '4px',
  cursor: 'pointer',
  fontWeight: 'bold'
});

export default WarRoom;
