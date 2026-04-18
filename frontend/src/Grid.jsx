import React, { useState } from 'react';

/**
 * Helper to interpolate colors from black (#1a1a2e) to red (#e63946)
 */
function getFireColor(spread) {
  if (spread <= 0) return '#1a1a2e';
  const r = Math.floor(26 + (230 - 26) * spread);
  const g = Math.floor(26 + (57 - 26) * spread);
  const b = Math.floor(46 + (70 - 46) * spread);
  return `rgb(${r}, ${g}, ${b})`;
}

function Grid({ gridData, fogOfWarData }) {
  const [tooltip, setTooltip] = useState(null);

  if (!gridData || gridData.length === 0) return <div>Grid loading...</div>;

  return (
    <div style={{ position: 'relative', display: 'inline-block' }}>
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(10, 48px)',
        gridTemplateRows: 'repeat(10, 48px)',
        gap: '2px',
        background: '#0f1117',
        border: '2px solid #333'
      }}>
        {gridData.map((row, i) =>
          row.map((cell, j) => {
            const isFog = fogOfWarData && fogOfWarData[i]?.[j] === 0;
            const bgStr = isFog ? '#2a2a3e' : getFireColor(cell.fire_spread);
            const highCas = cell.casualty_count > 10;
            
            const hasFireTruck = cell.resources_deployed?.includes('fire_truck');
            const hasParamedic = cell.resources_deployed?.includes('paramedic');

            return (
              <div
                key={`${i}-${j}`}
                className={highCas && !isFog ? 'pulsing-red' : ''}
                style={{
                  width: '48px',
                  height: '48px',
                  backgroundColor: bgStr,
                  opacity: isFog ? 0.4 : 1,
                  position: 'relative',
                  cursor: 'pointer',
                  border: isFog ? '1px solid #111' : '1px solid #444',
                  transition: 'background-color 0.3s ease'
                }}
                onMouseEnter={(e) => {
                   if(isFog) return;
                   setTooltip({
                      x: e.clientX, y: e.clientY,
                      data: cell
                   });
                }}
                onMouseLeave={() => setTooltip(null)}
              >
                 {!isFog && hasFireTruck && (
                   <div style={{
                     width: '12px', height: '12px', borderRadius: '50%', background: '#4a90e2', 
                     position: 'absolute', top: '4px', left: '4px'
                   }} />
                 )}
                 {!isFog && hasParamedic && (
                   <div style={{
                     width: '12px', height: '12px', background: '#2a9d8f', 
                     position: 'absolute', bottom: '4px', right: '4px',
                     display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#fff', fontSize: '10px', fontWeight: 'bold'
                   }}>+</div>
                 )}
              </div>
            );
          })
        )}
      </div>

      {tooltip && (
        <div style={{
          position: 'fixed',
          top: tooltip.y + 10,
          left: tooltip.x + 10,
          background: 'rgba(0,0,0,0.9)',
          color: '#fff',
          padding: '8px',
          borderRadius: '4px',
          fontSize: '12px',
          pointerEvents: 'none',
          zIndex: 1000,
          border: '1px solid #555'
        }}>
          <div>Zone: ({tooltip.data.x}, {tooltip.data.y})</div>
          <div>Fire Spread: {tooltip.data.fire_spread?.toFixed(2)}</div>
          <div>Casualties: {tooltip.data.casualty_count}</div>
          <div>Infra Dmg: {tooltip.data.infrastructure_damage?.toFixed(2)}</div>
          <div>Resources: {tooltip.data.resources_deployed?.join(', ') || 'None'}</div>
          {tooltip.data.is_evacuated && <div style={{color: '#e9c46a'}}>Evacuated</div>}
          {tooltip.data.has_icp && <div style={{color: '#4a90e2'}}>ICP</div>}
        </div>
      )}
    </div>
  );
}

export default Grid;
