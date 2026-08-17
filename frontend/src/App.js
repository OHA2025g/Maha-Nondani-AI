import "@/App.css";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "@/context/AuthContext";
import Layout from "@/components/Layout";
import { Loader } from "@/components/kit";
import Login from "@/pages/Login";
import Executive from "@/pages/Executive";
import ExecutiveWorkspaces from "@/pages/ExecutiveWorkspaces";
import Forecast from "@/pages/Forecast";
import Risk from "@/pages/Risk";
import Fraud from "@/pages/Fraud";
import Office from "@/pages/Office";
import Refund from "@/pages/Refund";
import Citizen from "@/pages/Citizen";
import Asr from "@/pages/Asr";
import WorkQueue from "@/pages/WorkQueue";
import Profile from "@/pages/Profile";
import Admin from "@/pages/Admin";
import AdminData from "@/pages/AdminData";
import PendingLabs from "@/pages/PendingLabs";
import PublicPortal from "@/pages/PublicPortal";

function Protected({ children }) {
  const { user } = useAuth();
  if (user === null) return <div className="h-screen bg-app flex items-center justify-center"><Loader label="Authenticating…" /></div>;
  if (!user) return <Navigate to="/login" replace />;
  return children;
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/public" element={<PublicPortal />} />
      <Route element={<Protected><Layout /></Protected>}>
        <Route path="/" element={<Executive />} />
        <Route path="/executive/workspaces/:workspaceId" element={<ExecutiveWorkspaces />} />
        <Route path="/forecast" element={<Forecast />} />
        <Route path="/risk" element={<Risk />} />
        <Route path="/fraud" element={<Fraud />} />
        <Route path="/office" element={<Office />} />
        <Route path="/refund" element={<Refund />} />
        <Route path="/citizen" element={<Citizen />} />
        <Route path="/asr" element={<Asr />} />
        <Route path="/work" element={<WorkQueue />} />
        <Route path="/profile" element={<Profile />} />
        <Route path="/admin" element={<Admin />} />
        <Route path="/admin/data" element={<AdminData />} />
        <Route path="/labs" element={<PendingLabs />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <div className="App">
      <AuthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </AuthProvider>
    </div>
  );
}
