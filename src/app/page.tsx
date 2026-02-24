import { Radar } from "@/components/Radar";

export default function Home() {
  return (
    <div className="container">
      <header className="header">
        <div>
          <h1>What Changed Radar</h1>
          <span className="header-subtitle">Signal, not noise.</span>
        </div>
        <nav className="nav-links">
          <a href="/settings">Settings</a>
        </nav>
      </header>

      <Radar />
    </div>
  );
}
