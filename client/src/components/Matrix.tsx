import React, { useMemo } from 'react';

interface MatrixProps {
  requirements: any[];
  links: any[];
  onToggleLink: (sourceId: string, targetId: string, exists: boolean) => void;
}

const TraceabilityMatrix: React.FC<MatrixProps> = ({ requirements, links, onToggleLink }) => {
  const linkMap = useMemo(() => {
    const map = new Map();
    links.forEach(l => {
      map.set(`${l.source_id}-${l.target_id}`, l._id);
      map.set(`${l.target_id}-${l.source_id}`, l._id);
    });
    return map;
  }, [links]);

  return (
    <div className="overflow-x-auto rounded-lg border border-gray-200 shadow-sm">
      <table className="min-w-full border-collapse bg-white">
        <thead>
          <tr>
            <th className="border border-gray-200 p-3 bg-gray-50 text-xs font-bold text-gray-700 uppercase tracking-wider text-left">Вимога \ Вимога</th>
            {requirements.map(r => (
              <th key={r._id} className="border border-gray-200 p-2 rotate-90 h-32 whitespace-nowrap text-[10px] bg-gray-50 font-bold text-gray-600">
                {r.custom_id}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {requirements.map(r1 => (
            <tr key={r1._id} className="hover:bg-gray-50 transition">
              <td className="border border-gray-200 p-3 font-bold text-xs bg-gray-50 text-gray-700">{r1.custom_id}</td>
              {requirements.map(r2 => {
                const linkId = linkMap.get(`${r1._id}-${r2._id}`);
                const hasLink = !!linkId;
                const isSame = r1._id === r2._id;
                return (
                  <td 
                    key={r2._id} 
                    onClick={() => !isSame && onToggleLink(r1._id, r2._id, hasLink)}
                    className={`border border-gray-200 p-2 text-center cursor-pointer transition-all duration-200 ${hasLink ? 'bg-blue-600 text-white font-bold' : 'text-transparent hover:bg-blue-50'} ${isSame ? 'bg-gray-200 cursor-not-allowed' : ''}`}
                    title={!isSame ? `${r1.custom_id} ↔ ${r2.custom_id}` : ''}
                  >
                    {hasLink ? 'X' : '+'}
                  </td>
                );
              })}
            </tr>
          ))}
          {requirements.length === 0 && (
            <tr>
              <td colSpan={requirements.length + 1} className="p-8 text-center text-gray-500 italic">
                Немає даних для побудови матриці
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
};

export default TraceabilityMatrix;
