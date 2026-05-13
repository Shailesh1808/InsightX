export default function MainContent({ children }) {
  return (
    <div
      className="min-h-screen bg-gray-50"
      style={{ marginLeft: 260 }}
    >
      <div className="max-w-5xl mx-auto px-6 py-6">
        {children}
      </div>
    </div>
  )
}
