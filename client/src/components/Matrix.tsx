import React, { useMemo, useState } from "react";

interface MatrixProps {
  requirements: any[];
  links: any[];
  onToggleLink: (sourceId: string, targetId: string, exists: boolean) => void;
  onAcceptLink?: (linkId: string) => void;
}

const TraceabilityMatrix: React.FC<MatrixProps> = ({
  requirements,
  links,
  onToggleLink,
  onAcceptLink,
}) => {
  const [hoveredRow, setHoveredRow] = useState<string | null>(null);
  const [hoveredCol, setHoveredCol] = useState<string | null>(null);

  const linkMap = useMemo(() => {
    const map = new Map();
    links.forEach((l) => {
      map.set(`${l.source_id}-${l.target_id}`, l._id);
      map.set(`${l.target_id}-${l.source_id}`, l._id);
    });
    return map;
  }, [links]);

  return (
    <div className="overflow-x-auto rounded-lg border border-gray-200 shadow-md max-h-[700px]">
      <table className="min-w-full border-separate border-spacing-0 bg-white">
        <thead className="sticky top-0 z-20">
          <tr>
            <th className="sticky left-0 top-0 z-30 border border-gray-200 p-4 bg-gray-100 text-xs font-black text-blue-800 uppercase tracking-widest text-center min-w-[120px] shadow-[2px_2px_5px_rgba(0,0,0,0.05)]">
              Вимога <br /> ↓ Джерело \ Ціль →
            </th>
            {requirements.map((r) => (
              <th
                key={r._id}
                className={`border border-gray-200 p-0 h-40 bg-gray-50 transition-colors duration-200 min-w-[40px] relative ${hoveredCol === r._id ? "bg-blue-100" : ""}`}
                title={`${r.custom_id}: ${r.text}`}
              >
                <div
                  className="absolute bottom-4 left-1/2 -translate-x-1/2 vertical-text font-bold text-[11px] text-gray-700 tracking-tighter whitespace-nowrap"
                  style={{
                    writingMode: "vertical-rl",
                    transform: "rotate(180deg)",
                  }}
                >
                  {r.custom_id}
                </div>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {requirements.map((r1, rowIndex) => (
            <tr
              key={r1._id}
              onMouseEnter={() => setHoveredRow(r1._id)}
              onMouseLeave={() => setHoveredRow(null)}
              className="transition-colors duration-150"
            >
              <td
                className={`sticky left-0 z-10 border border-gray-200 p-3 font-bold text-xs bg-gray-50 text-gray-800 shadow-[2px_0_5px_rgba(0,0,0,0.03)] transition-colors duration-200 ${hoveredRow === r1._id ? "bg-blue-100" : ""}`}
                title={`${r1.custom_id}: ${r1.text}`}
              >
                {r1.custom_id}
              </td>
              {requirements.map((r2) => {
                const link = links.find(
                  (l) =>
                    (l.source_id === r1._id && l.target_id === r2._id) ||
                    (l.source_id === r2._id && l.target_id === r1._id),
                );
                const hasLink = !!link;
                const isPreview =
                  hasLink &&
                  link.experiment_id !== null &&
                  link.is_applied !== true;
                const isSame = r1._id === r2._id;

                const isHighlighted =
                  hoveredRow === r1._id || hoveredCol === r2._id;

                const handleClick = () => {
                  if (isSame) return;
                  if (isPreview && onAcceptLink) {
                    onAcceptLink(link._id);
                  } else {
                    onToggleLink(r1._id, r2._id, hasLink);
                  }
                };

                return (
                  <td
                    key={r2._id}
                    onMouseEnter={() => setHoveredCol(r2._id)}
                    onMouseLeave={() => setHoveredCol(null)}
                    onClick={handleClick}
                    className={`
                      border border-gray-100 p-2 text-center cursor-pointer transition-all duration-200 text-sm font-bold
                      ${hasLink ? (isPreview ? "bg-amber-500/20 text-amber-700 border-amber-300 border-2 border-dashed" : "bg-blue-600 text-white hover:bg-blue-700") : "text-transparent hover:bg-blue-50"} 
                      ${isSame ? "bg-gray-100 cursor-not-allowed text-gray-300" : ""}
                      ${!isSame && isHighlighted && !hasLink ? "bg-blue-50/50 text-blue-300" : ""}
                      ${!isSame && hoveredRow === r1._id && hoveredCol === r2._id ? "ring-2 ring-inset ring-blue-400 z-10" : ""}
                    `}
                    title={
                      !isSame
                        ? `ДЖЕРЕЛО: ${r1.custom_id}\n${r1.text}\n\nЦІЛЬ: ${r2.custom_id}\n${r2.text}${isPreview ? "\n\n(ПОПЕРЕДНІЙ ПЕРЕГЛЯД - НАТИСНІТЬ ЩОБ ПРИЙНЯТИ)" : ""}`
                        : ""
                    }
                  >
                    {isSame ? "—" : hasLink ? (isPreview ? "?" : "X") : "+"}
                  </td>
                );
              })}
            </tr>
          ))}
          {requirements.length === 0 && (
            <tr>
              <td
                colSpan={requirements.length + 1}
                className="p-12 text-center text-gray-400 italic bg-gray-50"
              >
                Завантажте вимоги, щоб побачити матрицю
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
};

export default TraceabilityMatrix;
