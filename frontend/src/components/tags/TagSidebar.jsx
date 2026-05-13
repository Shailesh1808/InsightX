import { useTags, useTagPreferences } from '../../hooks/useTags.js'

export default function TagSidebar({ selectedTags, onTagToggle }) {
  const { data: tagsData, isLoading } = useTags()
  const tags = tagsData?.tags || []

  if (isLoading) {
    return (
      <div className="px-3 space-y-1">
        {Array.from({ length: 8 }).map((_, i) => (
          <div key={i} className="skeleton h-7 w-full rounded" />
        ))}
      </div>
    )
  }

  return (
    <div className="px-2 space-y-0.5">
      {tags.map((tag) => {
        const isSelected = selectedTags.includes(tag.name)
        return (
          <button
            key={tag.name}
            onClick={() => onTagToggle(tag.name)}
            className={`w-full flex items-center justify-between px-2 py-1.5 rounded text-sm transition-colors text-left ${
              isSelected
                ? 'bg-gray-900 text-white'
                : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
            }`}
          >
            <span className="truncate">{tag.name}</span>
            <span className={`text-xs ml-2 flex-shrink-0 ${isSelected ? 'text-gray-300' : 'text-gray-400'}`}>
              {tag.count}
            </span>
          </button>
        )
      })}
    </div>
  )
}
