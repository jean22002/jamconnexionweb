import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { SiteSocialFooter } from "./components/SiteSocialFooter";
import { ScrollToTop } from "./components/ScrollToTop";
import { VisitTracker } from "./components/VisitTracker";
import { Suspense } from "react";
import { lazy } from "./utils/lazyWithReload";
import { Toaster } from "sonner";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { BadgeProvider } from "./context/BadgeContext";
import PWAPrompt from "./components/PWAPrompt";
import PushNotificationPrompt from "./components/PushNotificationPrompt";
import ChatPopupManager from "./components/ChatPopupManager";
import AdConsentBanner from "./components/AdConsentBanner";
import "leaflet/dist/leaflet.css";
import "./App.css";

// Pages critiques (chargées immédiatement)
import Landing from "./pages/Landing";
import Auth from "./pages/Auth";
import { BirthDatePrompt } from "./components/BirthDatePrompt";

// Pages non-critiques (chargées à la demande)
const MusicianDashboard = lazy(() => import("./pages/MusicianDashboard"));
const VenueDashboard = lazy(() => import("./pages/VenueDashboard"));
const MelomaneDashboard = lazy(() => import("./pages/MelomaneDashboard"));
const VenueDetail = lazy(() => import("./pages/VenueDetail"));
const MusicianDetail = lazy(() => import("./pages/MusicianDetail"));
const MelomaneDetail = lazy(() => import("./pages/MelomaneDetail"));
const Messages = lazy(() => import("./pages/Messages"));
const MessagesImproved = lazy(() => import("./pages/MessagesImproved"));
const FAQ = lazy(() => import("./pages/FAQ"));
const VenueRegister = lazy(() => import("./pages/VenueRegister"));
const MusicianRegister = lazy(() => import("./pages/MusicianRegister"));
// Build 212 — Sync mobile : /pricing redirige désormais vers /tarifs (page canonique).
// L'ancien composant Pricing.jsx est conservé dans le repo mais plus routé.
const Tarifs = lazy(() => import("./pages/Tarifs"));
const PaymentSuccess = lazy(() => import("./pages/PaymentSuccess"));
const PaymentCancel = lazy(() => import("./pages/PaymentCancel"));
const TrialExpired = lazy(() => import("./pages/TrialExpired"));
const CGU = lazy(() => import("./pages/CGU"));
const CGV = lazy(() => import("./pages/CGV"));
const Cookies = lazy(() => import("./pages/Cookies"));
const Privacy = lazy(() => import("./pages/Privacy"));
const Blog = lazy(() => import("./pages/Blog"));
const BlogPost = lazy(() => import("./pages/BlogPost"));
const About = lazy(() => import("./pages/About"));
const MapExplorer = lazy(() => import("./pages/MapExplorer"));
const BadgesPage = lazy(() => import("./pages/BadgesPage"));
const LeaderboardPage = lazy(() => import("./pages/LeaderboardPage"));
const NotificationSettingsPage = lazy(() => import("./pages/NotificationSettingsPage"));
const AdminDashboard = lazy(() => import("./pages/AdminDashboard"));
const ProposalPage = lazy(() => import("./pages/ProposalPage"));
const GusoRequestPage = lazy(() => import("./pages/GusoRequestPage"));
const AdminAnalytics = lazy(() => import("./pages/AdminAnalytics"));
const AnalyticsPage = lazy(() => import("./pages/AnalyticsPage"));
const UserHistoryPage = lazy(() => import("./pages/UserHistoryPage"));
const MyReportsPage = lazy(() => import("./pages/MyReportsPage"));
const VerifyEmail = lazy(() => import("./pages/VerifyEmail"));
const CheckEmail = lazy(() => import("./pages/CheckEmail"));
const ForgotPassword = lazy(() => import("./pages/ForgotPassword"));
const ResetPassword = lazy(() => import("./pages/ResetPassword"));
const Contact = lazy(() => import("./pages/Contact"));
const ModerationSettingsPage = lazy(() => import("./pages/ModerationSettingsPage"));

// Loading fallback component
const PageLoader = () => (
  <div className="min-h-screen flex items-center justify-center bg-background">
    <div className="text-center">
      <div className="w-12 h-12 border-4 border-primary border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
      <p className="text-muted-foreground animate-pulse">Chargement...</p>
    </div>
  </div>
);

const ProtectedRoute = ({ children, allowedRole }) => {
  const { user, loading } = useAuth();
  
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <div className="w-8 h-8 border-2 border-primary border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }
  
  if (!user) {
    const next = window.location.pathname + window.location.search;
    return <Navigate to={(next.startsWith("/propositions/") || next.startsWith("/guso/demandes/")) ? `/auth?next=${encodeURIComponent(next)}` : "/auth"} replace />;
  }
  
  if (allowedRole && user.role !== allowedRole) {
    return <Navigate to={user.role === "admin" ? "/admin/reports" : user.role === "musician" ? "/musician" : user.role === "venue" ? "/venue" : "/melomane"} replace />;
  }
  
  return children;
};

const PublicRoute = ({ children }) => {
  const { user, loading } = useAuth();
  
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <div className="w-8 h-8 border-2 border-primary border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }
  
  if (user) {
    const next = new URLSearchParams(window.location.search).get("next");
    if (next && next.startsWith("/") && !next.startsWith("//")) return <Navigate to={next} replace />;
    return <Navigate to={user.role === "admin" ? "/admin/reports" : user.role === "musician" ? "/musician" : user.role === "venue" ? "/venue" : "/melomane"} replace />;
  }
  
  return children;
};

function App() {
  return (
    <AuthProvider>
      <BadgeProvider>
        <BrowserRouter>
        <ScrollToTop />
        <VisitTracker />
          <Toaster 
            position="top-right" 
            toastOptions={{
              className: "glassmorphism text-foreground",
            }}
          />
          <PWAPrompt />
          <PushNotificationPrompt />
          <ChatPopupManager />
          <AdConsentBanner />
          <BirthDatePrompt />
          <Suspense fallback={<PageLoader />}>
          <Routes>
            <Route path="/" element={<Landing />} />
            <Route path="/auth" element={<PublicRoute><Auth /></PublicRoute>} />
            <Route path="/tarifs" element={<Tarifs />} />
            {/* Build 212 — Sync mobile : /pricing devient un alias historique redirigé vers /tarifs (page canonique à jour). */}
            <Route path="/pricing" element={<Navigate to="/tarifs" replace />} />
            <Route path="/venue/:id" element={<VenueDetail />} />
            <Route path="/musician/:id" element={<MusicianDetail />} />
            <Route path="/melomane/:id" element={<MelomaneDetail />} />
            <Route path="/map" element={<MapExplorer />} />
            <Route path="/badges" element={<ProtectedRoute><BadgesPage /></ProtectedRoute>} />
            <Route path="/leaderboard" element={<LeaderboardPage />} />
            <Route path="/notification-settings" element={<ProtectedRoute><NotificationSettingsPage /></ProtectedRoute>} />
            <Route path="/my-reports" element={<ProtectedRoute><MyReportsPage /></ProtectedRoute>} />
            <Route path="/admin/reports" element={<ProtectedRoute allowedRole="admin"><AdminDashboard /></ProtectedRoute>} />
            <Route path="/admin/analytics-v2" element={<ProtectedRoute allowedRole="admin"><AdminAnalytics /></ProtectedRoute>} />
            <Route path="/admin/analytics" element={<ProtectedRoute allowedRole="admin"><AnalyticsPage /></ProtectedRoute>} />
            <Route path="/admin/moderation-settings" element={<ProtectedRoute allowedRole="admin"><ModerationSettingsPage /></ProtectedRoute>} />
            <Route path="/admin/user/:userId/history" element={<ProtectedRoute allowedRole="admin"><UserHistoryPage /></ProtectedRoute>} />
            <Route path="/verify-email" element={<VerifyEmail />} />
            <Route path="/check-email" element={<CheckEmail />} />
            <Route path="/forgot-password" element={<ForgotPassword />} />
            <Route path="/reset-password" element={<ResetPassword />} />
            <Route path="/contact" element={<Contact />} />
            <Route path="/cgu" element={<CGU />} />
            <Route path="/cgv" element={<CGV />} />
            <Route path="/cookies" element={<Cookies />} />
            <Route path="/confidentialite" element={<Privacy />} />
            <Route path="/blog" element={<Blog />} />
            <Route path="/blog/:slug" element={<BlogPost />} />
            <Route path="/a-propos" element={<About />} />
            <Route 
              path="/musician" 
              element={
                <ProtectedRoute allowedRole="musician">
                  <MusicianDashboard />
                </ProtectedRoute>
              } 
            />
          <Route 
            path="/venue" 
            element={
              <ProtectedRoute allowedRole="venue">
                <VenueDashboard />
              </ProtectedRoute>
            } 
          />
          <Route 
            path="/melomane" 
            element={
              <ProtectedRoute allowedRole="melomane">
                <MelomaneDashboard />
              </ProtectedRoute>
            } 
          />
          <Route 
            path="/trial-expired" 
            element={
              <ProtectedRoute allowedRole="venue">
                <TrialExpired />
              </ProtectedRoute>
            } 
          />
          <Route 
            path="/payment/success" 
            element={<PaymentSuccess />} 
          />
          <Route 
            path="/payment/cancel" 
            element={<PaymentCancel />} 
          />
          <Route path="/propositions/:id" element={<ProtectedRoute><ProposalPage /></ProtectedRoute>} />
          <Route path="/guso/demandes/:id" element={<ProtectedRoute><GusoRequestPage /></ProtectedRoute>} />
          <Route path="/messages" element={<ProtectedRoute><Messages /></ProtectedRoute>} />
          <Route path="/messages-improved" element={<ProtectedRoute><MessagesImproved /></ProtectedRoute>} />
          <Route path="/leaderboard" element={<LeaderboardPage />} />
          <Route path="/faq" element={<FAQ />} />
          <Route path="/venue-register" element={<VenueRegister />} />
          <Route path="/musician-register" element={<MusicianRegister />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
        </Suspense>
          <SiteSocialFooter />
      </BrowserRouter>
      </BadgeProvider>
    </AuthProvider>
  );
}

export default App;
