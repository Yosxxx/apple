// "Motion" in the menu bar: a small window with the switches
import { ChevronDown } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import MotionSwitches from './MotionSwitches';

export default function MotionMenu() {
  return (
    <Popover>
      <PopoverTrigger asChild>
        <Button variant="text" size="caption">
          Motion
          <ChevronDown aria-hidden="true" />
        </Button>
      </PopoverTrigger>
      <PopoverContent align="end" aria-label="Motion" className="divide-y divide-border">
        <MotionSwitches />
      </PopoverContent>
    </Popover>
  );
}
