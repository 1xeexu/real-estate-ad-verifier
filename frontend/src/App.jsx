// frontend/src/App.jsx

import { useState } from "react";
import Search from "./pages/Search";
import Compare from "./pages/Compare";

function App() {
  const [verificationId, setVerificationId] = useState(null);

  return verificationId ? (
    <Compare
      verificationId={verificationId}
      onBack={() => setVerificationId(null)}
    />
  ) : (
    <Search onVerified={setVerificationId} />
  );
}

export default App;