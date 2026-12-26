import * as React from "react"
import { cn } from "cn"
import { RadioGroup as RadioGroupPrimitive } from "radix-ui"

function RadioGroup({
  className,
  ...props
}: React.ComponentProps<typeof RadioGroupPrimitive.Root>) {
  return (
    <RadioGroupPrimitive.Root
      data-slot="radio-group"
      className={cn("flex", className)}
      {...props}
    />
  )
}

/** our own look: a dot in the colour it stands for, with a ring around the chosen one */
function RadioGroupItem({
  className,
  colour,
  ...props
}: React.ComponentProps<typeof RadioGroupPrimitive.Item> & { colour: string }) {
  return (
    <RadioGroupPrimitive.Item
      data-slot="radio-group-item"
      className={cn(
        "group grid size-11 shrink-0 cursor-pointer place-items-center rounded-full border-0 bg-transparent p-0",
        className
      )}
      {...props}
    >
      <span className="grid size-8 place-items-center rounded-full border border-solid border-transparent group-data-[state=checked]:border-foreground">
        <span
          className="size-[22px] rounded-full border border-solid border-input"
          style={{ background: colour }}
        />
      </span>
    </RadioGroupPrimitive.Item>
  )
}

export { RadioGroup, RadioGroupItem }
