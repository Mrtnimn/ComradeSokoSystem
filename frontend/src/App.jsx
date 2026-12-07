import { AuthProvider } from './context/AuthContext';

export default function App() {
  return (
    <AuthProvider>
      <main id="main-content" tabIndex={-1} className="container">
        <h1>ComradeSoko</h1>
        <p>Frontend foundation Stage 1 ready.</p>
      </main>
    </AuthProvider>
  );
}
