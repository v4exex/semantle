import { Route, Routes } from "react-router";
import Game from "./routes/Game";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Game />} />
    </Routes>
  );
}
