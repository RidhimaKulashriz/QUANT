import Header from "./components/Header";
import Hero from "./components/Hero";
import Scope from "./components/Scope";
import Strength from "./components/Strength";
import Limits from "./components/Limits";
import Footer from "./components/Footer";

export default function App() {
  return (
    <div id="top">
      <Header />
      <main>
        <div id="about">
          <Hero />
        </div>
        <Scope />
        <Strength />
        <Limits />
      </main>
      <Footer />
    </div>
  );
}
