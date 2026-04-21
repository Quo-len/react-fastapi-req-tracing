import { Handle, Position, type NodeProps } from "reactflow";

const TraceableNode = ({ data }: NodeProps) => {
  const handleStyle =
    "w-1.5 h-1.5 !bg-blue-300 border-none hover:!bg-blue-500 transition-colors";

  return (
    <div className="bg-white border border-gray-300 rounded px-3 py-1.5 min-w-[120px] text-center shadow-sm">
      <Handle type="source" position={Position.Top} className={handleStyle} />
      <Handle type="target" position={Position.Top} className={handleStyle} />
      <Handle
        type="source"
        position={Position.Bottom}
        className={handleStyle}
      />
      <Handle
        type="target"
        position={Position.Bottom}
        className={handleStyle}
      />
      <Handle type="source" position={Position.Left} className={handleStyle} />
      <Handle type="target" position={Position.Left} className={handleStyle} />
      <Handle type="source" position={Position.Right} className={handleStyle} />
      <Handle type="target" position={Position.Right} className={handleStyle} />

      <div className="text-[11px] font-bold text-gray-700 truncate">
        {data.label}
      </div>
    </div>
  );
};

export default TraceableNode;
