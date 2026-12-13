import { BrowserRouter as Router, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { Toaster } from 'react-hot-toast'; 
import Login from './pages/Login';
import Home from './pages/Home';
import OpenPassport from './pages/OpenPassport';
import Dashboard from './pages/Dashboard';
import CreateDPP from './pages/CreateDPP';
import EditDPP from './pages/EditDPP'; // Import EditDPP
import UserManagement from './pages/UserManagement';
import UserProfile from './pages/UserProfile';
import UploadAASX from './pages/UploadAASX';
import SparqlQuery from './pages/SparqlQuery';
import PassportPage from './pages/PassportPage';
import PublicPassportPage from './pages/PublicPassportPage';
import Layout from './components/Layout';
import './styles/App.css'; 

// Simple auth guard. Without a login, "/" is the public front door
const PrivateRoute = ({ children }) => {
  const { pathname, search } = useLocation();
  if (localStorage.getItem('token')) return children;
  if (pathname === '/') return <Home />;
  return <Navigate to={`/login?next=${encodeURIComponent(pathname + search)}`} />;
};

function App() {
  return (
    <Router>
      <Toaster position="top-right" reverseOrder={false} /> 
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/lookup" element={<Home />} />
        <Route path="/p/:token" element={<PublicPassportPage />} />
        
        {/* All protected routes are now children of the Layout route */}
        <Route 
          path="/" 
          element={
            <PrivateRoute>
              <Layout />
            </PrivateRoute>
          }
        >
          <Route index element={<Navigate to="/dashboard" />} />
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="passports/:id" element={<PassportPage />} />
          <Route path="open/:token" element={<OpenPassport />} />
          <Route path="create-dpp" element={<CreateDPP />} />
          <Route path="edit-dpp/:id" element={<EditDPP />} /> {/* Add Edit Route */}
          <Route path="upload-aasx" element={<UploadAASX />} />
          <Route path="sparql" element={<SparqlQuery />} />
          <Route path="users" element={<UserManagement />} />
          <Route path="profile" element={<UserProfile />} />
        </Route>
      </Routes>
    </Router>
  );
}

export default App;