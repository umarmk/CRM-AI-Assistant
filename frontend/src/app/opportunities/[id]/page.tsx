"use client";

import { useParams } from "next/navigation";

import { TranscriptStudio } from "@/components/transcript-studio";

export default function OpportunityPage() {
  const params = useParams<{ id: string }>();
  return <TranscriptStudio opportunityId={params.id} />;
}
