import React, { useRef, useEffect } from 'react';

function EventLog({ logs }) {
  const scrollRef = useRef(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [logs]);

  const getColor = (eventStr) => {
    const sl = eventStr.toLowerCase();
    if (sl.includes('casualt')) return '#e63946'; // red
    if (sl.includes('fire')) return '#f4a261'; // orange
    if (sl.includes('action') || sl.includes('deploy') || sl.includes('evacuate')) return '#2a9d8f'; // green
    if (sl.includes('coordinat') || sl.includes('icp') || sl.includes('aid')) return '#457b9d'; // blue
    return '#ddd';
  };

  const reversedLogs = [...logs].reverse();

  return (
    <div style={{
      background: '#1a1a2e',
      border: '1px solid #333',
      borderRadius: '8px',
      padding: '1rem',
      height: '250px',
      overflowY: 'auto',
      display: 'flex',
      flexDirection: 'column',
      gap: '8px'
    }} ref={scrollRef}>
      <h3 style={{ margin: '0 0 10px 0', fontSize: '1rem' }}>Event Log</h3>
      {reversedLogs.map((log, idx) => {
        let text = `[Step ${log.step}] ${log.event}`;
        if (log.event === 'STEP' && log.data) {
           text = `[Step ${log.step}] Action: ${log.data.action?.type || 'None'}, Reward: ${log.data.reward?.toFixed(2)}`;
        } else if (log.event === 'START') {
           text = `[Step 0] Started ${log.data.task}`;
        } else if (log.event === 'END') {
           text = `[Step ${log.step}] Episode End. Score: ${log.data.final_score?.toFixed(2)}`;
        }
        
        return (
          <div key={idx} style={{ color: getColor(text), fontSize: '14px', fontFamily: 'monospace' }}>
            {text}
          </div>
        );
      })}
    </div>
  );
}

export default EventLog;
