export default function TagChip({ name, onClick, selected = false }) {
  return (
    <button
      onClick={onClick}
      className={`inline-flex items-center px-2 py-0.5 rounded text-xs border transition-colors ${
        selected
          ? 'bg-gray-900 text-white border-gray-900'
          : 'bg-white text-gray-700 border-gray-300 hover:border-gray-500'
      }`}
    >
      {name}
    </button>
  )
}
