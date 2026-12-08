import { Navigate, Route, Routes } from 'react-router-dom';
import AppShell from './components/AppShell';
import ComingSoon from './pages/ComingSoon';
import LoginPage from './pages/LoginPage';
import MessPage from './pages/MessPage';
import MorePage from './pages/MorePage';
import ResetPage from './pages/ResetPage';
import SignupPage from './pages/SignupPage';

export default function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route path="/" element={<Navigate to="/mess" replace />} />
        <Route path="/mess" element={<MessPage />} />
        <Route path="/archive" element={<ComingSoon title="Archive" about="Question papers, notes and books for every course." />} />
        <Route path="/lnf" element={<ComingSoon title="Lost & Found" about="Report something you've lost, or return something you've found." />} />
        <Route path="/listings" element={<ComingSoon title="Listings" about="Buy and sell things on campus." />} />
        <Route path="/more" element={<MorePage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/signup" element={<SignupPage />} />
        <Route path="/reset" element={<ResetPage />} />
        <Route path="*" element={<Navigate to="/mess" replace />} />
      </Route>
    </Routes>
  );
}
