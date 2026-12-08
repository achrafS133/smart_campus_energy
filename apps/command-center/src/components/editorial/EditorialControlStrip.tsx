import type { StackProfile } from "../../config/toolRegistry";
import { StackProfileSwitcher } from "../StackProfileSwitcher";

interface EditorialControlStripProps {
  profile: StackProfile;
  onChange: (profile: StackProfile) => void;
}

export function EditorialControlStrip({ profile, onChange }: EditorialControlStripProps) {
  return (
    <div className="editorial-control-strip -mx-4 border-b border-white/[0.06] px-6 py-12 sm:-mx-6 sm:px-10 lg:-mx-8 lg:px-14">
      <div className="flex flex-col gap-8 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <p className="editorial-eyebrow">Configuration</p>
          <h2 className="mt-4 font-display text-2xl font-bold uppercase tracking-tight text-white md:text-3xl">
            Profil de stack
          </h2>
        </div>
        <StackProfileSwitcher profile={profile} onChange={onChange} />
      </div>
    </div>
  );
}
