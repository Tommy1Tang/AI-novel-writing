import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import StoryListPage from './pages/StoryListPage'
import SettingsPage from './pages/SettingsPage'
import StoryDetailPage from './pages/StoryDetailPage'
import ChatPage from './pages/ChatPage'
import CharacterListPage from './pages/CharacterListPage'
import CharacterDetailPage from './pages/CharacterDetailPage'
import LocationListPage from './pages/LocationListPage'
import LocationDetailPage from './pages/LocationDetailPage'
import ItemListPage from './pages/ItemListPage'
import ItemDetailPage from './pages/ItemDetailPage'
import ForeshadowListPage from './pages/ForeshadowListPage'
import EventListPage from './pages/EventListPage'
import QuestListPage from './pages/QuestListPage'

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/stories" replace />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="/stories" element={<StoryListPage />} />
        <Route path="/stories/:storyId" element={<StoryDetailPage />} />
        <Route path="/stories/:storyId/chat" element={<ChatPage />} />
        <Route path="/stories/:storyId/characters" element={<CharacterListPage />} />
        <Route path="/stories/:storyId/characters/:characterId" element={<CharacterDetailPage />} />
        <Route path="/stories/:storyId/locations" element={<LocationListPage />} />
        <Route path="/stories/:storyId/locations/:locationId" element={<LocationDetailPage />} />
        <Route path="/stories/:storyId/items" element={<ItemListPage />} />
        <Route path="/stories/:storyId/items/:itemId" element={<ItemDetailPage />} />
        <Route path="/stories/:storyId/foreshadows" element={<ForeshadowListPage />} />
        <Route path="/stories/:storyId/events" element={<EventListPage />} />
        <Route path="/stories/:storyId/quests" element={<QuestListPage />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
