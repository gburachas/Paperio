import { BrowserRouter, Routes, Route, Link, useLocation } from 'react-router-dom'
import { FileText, Settings, FolderTree, Upload, Server } from 'lucide-react'
import PaperUpload from './components/PaperUpload'
import PaperList from './components/PaperList'
import PaperViewer from './components/PaperViewer'
import SettingsPanel from './components/SettingsPanel'
import ServicesConfig from './components/ServicesConfig'

function Navigation() {
  const location = useLocation()

  const navItems = [
    { path: '/', icon: Upload, label: 'Upload' },
    { path: '/papers', icon: FileText, label: 'Papers' },
    { path: '/settings', icon: Settings, label: 'Settings' },
    { path: '/services', icon: Server, label: 'Services' },
  ]

  return (
    <nav className="bg-white border-b border-gray-200 px-4 py-3">
      <div className="max-w-7xl mx-auto flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2">
          <FolderTree className="w-8 h-8 text-blue-600" />
          <span className="text-xl font-bold text-gray-900">Paperio</span>
        </Link>

        <div className="flex items-center gap-1">
          {navItems.map(({ path, icon: Icon, label }) => (
            <Link
              key={path}
              to={path}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg transition-colors ${
                location.pathname === path
                  ? 'bg-blue-100 text-blue-700'
                  : 'text-gray-600 hover:bg-gray-100'
              }`}
            >
              <Icon className="w-5 h-5" />
              <span className="font-medium">{label}</span>
            </Link>
          ))}
        </div>
      </div>
    </nav>
  )
}

function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gray-50">
        <Navigation />

        <main className="max-w-7xl mx-auto px-4 py-6">
          <Routes>
            <Route path="/" element={<PaperUpload />} />
            <Route path="/papers" element={<PaperList />} />
            <Route path="/papers/:id" element={<PaperViewer />} />
            <Route path="/settings" element={<SettingsPanel />} />
            <Route path="/services" element={<ServicesConfig />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}

export default App
