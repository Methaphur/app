import { Navigate, Route, Routes } from 'react-router-dom';
import AlertManager from './components/AlertManager';
import AppShell from './components/AppShell';
import BackButton from './components/BackButton';
import { RequireLogin } from './components/login';
import EditPost from './components/posts/EditPost';
import AddSemesterPage from './pages/archive/AddSemesterPage';
import ArchivePage from './pages/archive/ArchivePage';
import CoursePage from './pages/archive/CoursePage';
import LeaderboardPage from './pages/archive/LeaderboardPage';
import SemesterPage from './pages/archive/SemesterPage';
import SuggestCoursePage from './pages/archive/SuggestCoursePage';
import CareersPage from './pages/careers/CareersPage';
import OpportunityFormPage from './pages/careers/OpportunityFormPage';
import OpportunityPage from './pages/careers/OpportunityPage';
import EditClubPage from './pages/events/ClubFormPage';
import ClubPage from './pages/events/ClubPage';
import ClubsPage from './pages/events/ClubsPage';
import EventFormPage, { EditEventPage } from './pages/events/EventFormPage';
import EventPage from './pages/events/EventPage';
import EventsPage from './pages/events/EventsPage';
import ListingFormPage from './pages/listings/ListingFormPage';
import ListingPage from './pages/listings/ListingPage';
import ListingsPage from './pages/listings/ListingsPage';
import LnfFormPage from './pages/lnf/LnfFormPage';
import LnfItemPage from './pages/lnf/LnfItemPage';
import LnfPage from './pages/lnf/LnfPage';
import LoginPage from './pages/LoginPage';
import MessPage from './pages/MessPage';
import MorePage from './pages/MorePage';
import NotificationsPage from './pages/notifications/NotificationsPage';
import SettingsPage from './pages/notifications/SettingsPage';
import ResetPage from './pages/ResetPage';
import SignupPage from './pages/SignupPage';
import { HAS_ALERTS } from './native/alerts';
import NavTracker from './navigation/NavTracker';

export default function App() {
  return (
    <>
      <NavTracker />
      {HAS_ALERTS && <AlertManager />}
      {HAS_ALERTS && <BackButton />}
      <Routes>
        <Route element={<AppShell />}>
          <Route path="/" element={<Navigate to="/mess" replace />} />
          <Route path="/mess" element={<MessPage />} />
          <Route path="/archive" element={<ArchivePage />} />
          <Route path="/archive/leaderboard" element={<LeaderboardPage />} />
          <Route path="/archive/:code" element={<CoursePage />} />
          <Route path="/archive/:code/:semester" element={<SemesterPage />} />
          <Route element={<RequireLogin />}>
            <Route path="/archive/suggest" element={<SuggestCoursePage />} />
            <Route path="/archive/:code/add" element={<AddSemesterPage />} />
            <Route path="/lnf/new" element={<LnfFormPage />} />
            <Route path="/lnf/:id/edit" element={<EditPost section="lnf" form={LnfFormPage} />} />
            <Route path="/listings/new" element={<ListingFormPage />} />
            <Route path="/listings/:id/edit" element={<EditPost section="listings" form={ListingFormPage} />} />
            <Route path="/careers/new" element={<OpportunityFormPage />} />
            <Route path="/careers/:id/edit" element={<EditPost section="careers" form={OpportunityFormPage} />} />
            <Route path="/events/new" element={<EventFormPage />} />
            <Route path="/events/:id/edit" element={<EditEventPage />} />
            <Route path="/events/clubs/:id/edit" element={<EditClubPage />} />
            <Route path="/notifications" element={<NotificationsPage />} />
            <Route path="/notifications/settings" element={<SettingsPage />} />
          </Route>
          <Route path="/lnf" element={<LnfPage />} />
          <Route path="/lnf/:id" element={<LnfItemPage />} />
          <Route path="/listings" element={<ListingsPage />} />
          <Route path="/listings/:id" element={<ListingPage />} />
          <Route path="/careers" element={<CareersPage />} />
          <Route path="/careers/:id" element={<OpportunityPage />} />
          <Route path="/events" element={<EventsPage />} />
          <Route path="/events/clubs" element={<ClubsPage />} />
          <Route path="/events/clubs/:id" element={<ClubPage />} />
          <Route path="/events/:id" element={<EventPage />} />
          <Route path="/more" element={<MorePage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/signup" element={<SignupPage />} />
          <Route path="/reset" element={<ResetPage />} />
          <Route path="*" element={<Navigate to="/mess" replace />} />
        </Route>
      </Routes>
    </>
  );
}
