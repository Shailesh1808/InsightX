import { NavLink, useNavigate } from 'react-router-dom'
import { List, Share2, LogOut } from 'lucide-react'
import { useAuth } from '../../auth/AuthContext.jsx'
import PipelineStatus from '../pipeline/PipelineStatus.jsx'
import TagSidebar from '../tags/TagSidebar.jsx'
import { useTagPreferences } from '../../hooks/useTags.js'
import { useEffect, useState } from 'react'

export default function Sidebar({ selectedTags, onTagToggle }) {
  const { user, authLogout } = useAuth()
  const navigate = useNavigate()
  const { preferences, savePreferences } = useTagPreferences()

  const handleLogout = () => {
    authLogout()
    navigate('/login')
  }

  const handleTagToggle = (tagName) => {
    const next = selectedTags.includes(tagName)
      ? selectedTags.filter((t) => t !== tagName)
      : [...selectedTags, tagName]
    onTagToggle(next)
    savePreferences(next)
  }

  return (
    <div
      className="fixed left-0 top-0 h-screen bg-white border-r border-gray-200 flex flex-col"
      style={{ width: 260 }}
    >
      {/* Logo */}
      <div className="px-5 py-5 border-b border-gray-100">
        <div className="font-bold text-lg text-gray-900">InsightX</div>
        <div className="text-xs text-gray-400">Threat Intelligence</div>
      </div>

      {/* Navigation */}
      <nav className="px-3 py-3 border-b border-gray-100 space-y-1">
        <NavLink
          to="/feed"
          className={({ isActive }) =>
            `flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
              isActive
                ? 'bg-gray-900 text-white'
                : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
            }`
          }
        >
          <List className="w-4 h-4" />
          Feed
        </NavLink>
        <NavLink
          to="/graph"
          className={({ isActive }) =>
            `flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
              isActive
                ? 'bg-gray-900 text-white'
                : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
            }`
          }
        >
          <Share2 className="w-4 h-4" />
          Graph
        </NavLink>
      </nav>

      {/* Pipeline status */}
      <div className="border-b border-gray-100">
        <PipelineStatus />
      </div>

      {/* Topics */}
      <div className="flex-1 overflow-y-auto py-3">
        <div className="px-4 mb-2">
          <span className="text-xs font-semibold text-gray-400 uppercase tracking-wide">Topics</span>
        </div>
        <TagSidebar selectedTags={selectedTags} onTagToggle={handleTagToggle} />
      </div>

      {/* User */}
      <div className="border-t border-gray-100 px-4 py-4 flex items-center justify-between">
        <span className="text-xs text-gray-500 truncate flex-1">{user?.email}</span>
        <button
          onClick={handleLogout}
          className="ml-2 p-1.5 text-gray-400 hover:text-gray-700 hover:bg-gray-100 rounded transition-colors flex-shrink-0"
          title="Logout"
        >
          <LogOut className="w-4 h-4" />
        </button>
      </div>
    </div>
  )
}
