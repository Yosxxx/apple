// The model above a column of the comparison. The table itself is filled by scripts/site.ts: they tell each other
// about a choice with an event on the column
import { useEffect, useRef, useState } from 'react';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

interface Props {
  label: string;
  models: string[];
  first: string;
}
export default function ModelSelect({ label, models, first }: Props) {
  const [model, setModel] = useState(first);
  const place = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    const column = place.current!.closest<HTMLElement>('[data-column]')!;
    // the address may already have chosen another one: its name stands in the column
    const follow = () => setModel(column.querySelector('[data-model-name]')!.textContent!);
    follow();
    column.addEventListener('shown', follow);
    return () => column.removeEventListener('shown', follow);
  }, []);

  function choose(name: string) {
    place.current!.dispatchEvent(new CustomEvent('choose', { detail: name, bubbles: true }));
  }
  return (
    <span ref={place} className="flex justify-center">
      <Select value={model} onValueChange={choose}>
        <SelectTrigger aria-label={label}>
          <SelectValue>{model}</SelectValue>
        </SelectTrigger>
        <SelectContent>
          {models.map((name) => (
            <SelectItem key={name} value={name}>
              {name}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </span>
  );
}
