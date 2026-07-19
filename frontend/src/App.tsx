import { Routes, Route } from "react-router-dom";
import Layout from "./components/Layout.tsx";
import DailyDigest from "./pages/DailyDigest.tsx";
import Scheduled from "./pages/Scheduled.tsx";
import Settings from "./pages/Settings.tsx";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<DailyDigest />} />
        <Route path="scheduled" element={<Scheduled />} />
        <Route path="settings" element={<Settings />} />
      </Route>
    </Routes>
  );
}
