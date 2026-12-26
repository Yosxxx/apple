// The menu on a phone: it fills the screen
import { useEffect, useRef, useState } from 'react';
import { Button } from '@/components/ui/button';
import { Dialog, DialogClose, DialogContent, DialogTitle, DialogTrigger } from '@/components/ui/dialog';
import MotionSwitches from './MotionSwitches';

interface Link {
  name: string;
  to: string;
  current?: boolean;
}
interface Props {
  /** the big links: the products, or the pages of one product */
  links: Link[];
  /** below them: the other products */
  others?: Link[];
}
export default function PhoneMenu({ links, others }: Props) {
  const [open, setOpen] = useState(false);
  const followed = useRef(false);

  useEffect(() => {
    const wide = matchMedia('(min-width: 900px)');
    const close = () => setOpen(false);
    wide.addEventListener('change', close);
    return () => wide.removeEventListener('change', close);
  }, []);

  const item = ({ name, to, current }: Link, look: string) => (
    <li key={name}>
      <DialogClose asChild>
        <a className={look} href={to} aria-current={current ? 'true' : undefined} onClick={() => (followed.current = true)}>
          {name}
        </a>
      </DialogClose>
    </li>
  );
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="text" size="caption">
          Menu
        </Button>
      </DialogTrigger>
      <DialogContent
        className="inset-0 h-dvh w-full max-w-none translate-x-0 translate-y-0 content-start gap-0 overflow-y-auto rounded-none bg-background p-0"
        aria-describedby={undefined}
        // after a link the page goes to that place, not back to this button
        onCloseAutoFocus={(event) => {
          if (followed.current) event.preventDefault();
          followed.current = false;
        }}
      >
        <DialogTitle className="sr-only">Menu</DialogTitle>
        <div className="flex h-16 items-center justify-between px-(--margin)">
          <a className="label flex min-h-11 items-center" href="/">
            Apple
          </a>
          <DialogClose asChild>
            <Button variant="text" size="caption">
              Close
            </Button>
          </DialogClose>
        </div>
        <ul className="grid gap-5 px-(--margin) py-8">{links.map((link) => item(link, 'headline inline-block'))}</ul>
        {others && (
          <ul className="label mx-(--margin) mb-6 flex flex-wrap gap-x-6 border-0 border-y border-solid border-border py-4">
            {others.map((link) => item(link, 'flex min-h-11 items-center text-muted-foreground aria-[current]:text-foreground'))}
          </ul>
        )}
        <div className="px-(--margin) pb-6">
          <MotionSwitches />
        </div>
      </DialogContent>
    </Dialog>
  );
}
