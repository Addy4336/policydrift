import { Suspense } from "react";
import { SvanidhiComparison } from "@/components/svanidhi-comparison";

export const metadata = { title: "PM SVANidhi loan comparison | PolicyDrift" };

export default function ComparisonPage() {
  return <Suspense><SvanidhiComparison /></Suspense>;
}
