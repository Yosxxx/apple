"use client"

import * as React from "react"
import { cn } from "cn"
import { Switch as SwitchPrimitive } from "radix-ui"

function Switch({
  className,
  ...props
}: React.ComponentProps<typeof SwitchPrimitive.Root>) {
  return (
    <SwitchPrimitive.Root
      data-slot="switch"
      className={cn(
        "peer group/switch inline-flex h-6 w-10 shrink-0 cursor-pointer items-center rounded-full border border-input bg-transparent p-0 transition-colors duration-150 disabled:cursor-default data-[state=checked]:border-switch-on data-[state=checked]:bg-switch-on",
        className
      )}
      {...props}
    >
      <SwitchPrimitive.Thumb
        data-slot="switch-thumb"
        className={cn(
          "pointer-events-none block size-4 translate-x-[3px] rounded-full bg-muted-foreground transition-transform duration-150 data-[state=checked]:translate-x-[19px] data-[state=checked]:bg-switch-knob"
        )}
      />
    </SwitchPrimitive.Root>
  )
}

export { Switch }
