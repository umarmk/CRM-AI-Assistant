"use client";

import { useParams } from "next/navigation";

import { ReviewWorkbench } from "@/components/review-workbench";

export default function ReviewPage() {
  const params = useParams<{ runId: string }>();
  return <ReviewWorkbench runId={params.runId} />;
}
