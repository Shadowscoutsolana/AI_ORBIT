import { useParams } from "react-router-dom";

export default function FounderDetail() {
  const { id } = useParams();
  // TODO(M5): founder + company facts; run/view analysis with evidence snippets per talking point;
  // generate drafts (variants, tone/length), side-by-side with evidence; approve/edit; activity history; opt-out button
  return <h1>Founder #{id}</h1>;
}
