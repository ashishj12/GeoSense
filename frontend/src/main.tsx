import { createRoot } from "react-dom/client";
import "leaflet/dist/leaflet.css";
import "./style.css";
import { Workspace } from "./Workspace";

createRoot(document.getElementById("root")!).render(<Workspace />);
