// The four Next.js shapes an audit most often asks for. One per fix, smallest form.
// Read the props for the version in the project before copying them.

import Image from "next/image";
import Script from "next/script";
import dynamic from "next/dynamic";

// 1. The first screen's image: sized, prioritised, and discovered early (I2, I3, I4).
export function Hero() {
  return (
    <Image
      src="/hero.jpg"
      alt=""
      width={1600}
      height={900}
      sizes="100vw"
      priority
    />
  );
}

// 2. A third-party script that nothing above the fold needs (T2, F5).
export function Analytics() {
  return <Script src="https://example.com/analytics.js" strategy="lazyOnload" />;
}

// 3. A heavy component that only opens on a click (J2, F6).
const Chart = dynamic(() => import("./Chart"), { ssr: false });

// 4. The client boundary sits at the leaf that needs it, not at the page (F1).
//    The page stays a server component; only the interactive part carries "use client".
export function ReportPanel() {
  return (
    <section>
      <h2>Report</h2>
      <Chart />
    </section>
  );
}
