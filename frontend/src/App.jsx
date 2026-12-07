import { BrowserRouter, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout';
import ProtectedRoute from './components/ProtectedRoute';
import { AuthProvider } from './context/AuthContext';
import BrowsePage from './pages/BrowsePage';
import FresherStarterPage from './pages/FresherStarterPage';
import HomePage from './pages/HomePage';
import InboxPage from './pages/InboxPage';
import LeaversClearancePage from './pages/LeaversClearancePage';
import ListingDetailPage from './pages/ListingDetailPage';
import ListingFormPage from './pages/ListingFormPage';
import LoginPage from './pages/LoginPage';
import MyListingsPage from './pages/MyListingsPage';
import NotFoundPage from './pages/NotFoundPage';
import RegisterPage from './pages/RegisterPage';
import SellerPage from './pages/SellerPage';

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<HomePage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />

            <Route path="/browse" element={<BrowsePage />} />
            <Route path="/listings/:slug" element={<ListingDetailPage />} />
            <Route path="/leavers-clearance" element={<LeaversClearancePage />} />
            <Route path="/fresher-starter" element={<FresherStarterPage />} />
            <Route path="/s/:slug" element={<SellerPage />} />

            <Route
              path="/listings/new"
              element={
                <ProtectedRoute>
                  <ListingFormPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/listings/:slug/edit"
              element={
                <ProtectedRoute>
                  <ListingFormPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/my-listings"
              element={
                <ProtectedRoute>
                  <MyListingsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/inbox"
              element={
                <ProtectedRoute>
                  <InboxPage />
                </ProtectedRoute>
              }
            />

            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
