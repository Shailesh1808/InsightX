export default function SkeletonCard() {
  return (
    <div className="bg-white border border-gray-200 rounded-lg p-4 flex gap-4">
      <div className="w-1 rounded self-stretch skeleton" />
      <div className="flex-1 space-y-2">
        <div className="skeleton h-3 w-24 rounded" />
        <div className="skeleton h-4 w-3/4 rounded" />
        <div className="skeleton h-3 w-1/2 rounded" />
        <div className="flex gap-2 mt-2">
          <div className="skeleton h-5 w-16 rounded-full" />
          <div className="skeleton h-5 w-16 rounded-full" />
        </div>
      </div>
      <div className="flex flex-col items-end gap-2 min-w-[80px]">
        <div className="skeleton h-7 w-12 rounded" />
        <div className="skeleton h-5 w-16 rounded" />
        <div className="skeleton h-3 w-20 rounded" />
      </div>
    </div>
  )
}
