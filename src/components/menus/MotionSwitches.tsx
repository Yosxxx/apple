// The switches for how the page moves. They stand in the menu bar and in the phone menu, and follow each other
import { useSyncExternalStore } from 'react';
import { Switch } from '@/components/ui/switch';
import { changeSetting, isOn, watchSettings, type Setting } from '@/scripts/settings';

const SETTINGS: { id: Setting; name: string; text: string }[] = [
  { id: 'motion', name: 'Motion', text: 'Words and products move' },
  { id: 'replay', name: 'Always play', text: 'Everything comes in each time you scroll to it, not only once' },
  { id: 'smooth', name: 'Smooth scroll', text: 'The page glides after your mouse wheel' },
  { id: 'scrollbar', name: 'Scroll bar', text: 'A thin bar on the right shows where you are' },
];
const useSetting = (name: Setting) => useSyncExternalStore(watchSettings, () => isOn(name), () => true);

function Row({ id, name, text }: (typeof SETTINGS)[number]) {
  const checked = useSetting(id);
  const motion = useSetting('motion');
  // these two only count while Motion is on
  const disabled = (id === 'replay' || id === 'smooth') && !motion;
  return (
    <label className={`flex items-center justify-between gap-6 py-3.5 ${disabled ? 'opacity-45' : 'cursor-pointer'}`}>
      <span className="grid gap-1">
        <span className="text-(length:--label-size)/[24px] font-semibold">{name}</span>
        <span className="text-[14px]/[20px] text-muted-foreground">{text}</span>
      </span>
      <Switch checked={checked} disabled={disabled} onCheckedChange={(on) => changeSetting(id, on)} />
    </label>
  );
}
export default function MotionSwitches() {
  return SETTINGS.map((setting) => <Row key={setting.id} {...setting} />);
}
