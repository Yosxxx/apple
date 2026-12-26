// The colours of a product. The 3D model in the same [data-coloured] part takes the chosen one at once (scripts/products.ts)
import { useRef, useState } from 'react';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';

interface Props {
  label: string;
  colours: { name: string; hex: string; parts: Record<string, string> | null }[];
  align?: 'center' | 'start';
}
export default function ColourPicker({ label, colours, align = 'center' }: Props) {
  // without parts: as the model and its picture are already
  const [chosen, setChosen] = useState((colours.find((c) => !c.parts) ?? colours[0]).name);
  const place = useRef<HTMLDivElement>(null);

  function choose(name: string) {
    setChosen(name);
    const part = place.current!.closest<HTMLElement>('[data-coloured]')!;
    part.dataset.parts = JSON.stringify(colours.find((c) => c.name === name)!.parts);
    part.dispatchEvent(new Event('colour'));
  }
  return (
    <div ref={place} className={`grid gap-2 ${align === 'center' ? 'justify-items-center' : 'justify-items-start'}`}>
      <RadioGroup value={chosen} onValueChange={choose} aria-label={label} className={`-mx-1.5 flex flex-wrap ${align === 'center' ? 'justify-center' : ''}`}>
        {colours.map((colour) => (
          <RadioGroupItem key={colour.name} value={colour.name} aria-label={colour.name} title={colour.name} colour={colour.hex} />
        ))}
      </RadioGroup>
      <p className="text-[14px]/[20px] text-muted-foreground">{chosen}</p>
    </div>
  );
}
