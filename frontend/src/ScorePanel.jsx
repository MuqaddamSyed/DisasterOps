import React from 'react';
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';

function ProgressBar({ label, value }) {
  const color = value > 0.6 ? '#2a9d8f' : value > 0.4 ? '#e9c46a' : '#e63946';
  return (
    <div style={{ marginBottom: '8px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', marginBottom: '4px' }}>
        <span>{label}</span>
        <span>{value.toFixed(2)}</span>
      </div>
      <div style={{ background: '#333', width: '100%', height: '8px', borderRadius: '4px', overflow: 'hidden' }}>
        <div style={{ background: color, height: '100%', width: `${value * 100}%`, transition: 'width 0.3s ease' }}></div>
      </div>
    </div>
  );
}

function ScorePanel({ scoreData, history }) {
  const breakdown = scoreData?.breakdown || { survival: 0, clearance: 0, efficiency: 0, coordination: 0 };
  const finalScore = scoreData?.score || 0;

  return (
    <div style={{
      background: '#1a1a2e',
      border: '1px solid #333',
      borderRadius: '8px',
      padding: '1rem',
      display: 'flex',
      flexDirection: 'column',
      gap: '16px'
    }}>
      <div>
         <div style={{ fontSize: '24px', fontWeight: 'bold', marginBottom: '8px', color: '#fff' }}>
           Score: {finalScore.toFixed(2)}
         </div>
         <ProgressBar label="Survival" value={breakdown.survival} />
         <ProgressBar label="Clearance" value={breakdown.clearance} />
         <ProgressBar label="Efficiency" value={breakdown.efficiency} />
         <ProgressBar label="Coordination" value={breakdown.coordination} />
      </div>

      <div style={{ height: '120px', width: '100%' }}>
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={history}>
            <XAxis dataKey="step" stroke="#888" fontSize={10} />
            <YAxis domain={[0, 1]} stroke="#888" fontSize={10} />
            <Tooltip contentStyle={{ background: '#333', border: 'none', color: '#fff' }} />
            <Line type="monotone" dataKey="score" stroke="#4a90e2" strokeWidth={2} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export default ScorePanel;
