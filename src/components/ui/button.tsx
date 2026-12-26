import * as React from "react"
import { cva, type VariantProps } from "class-variance-authority"
import { cn } from "cn"
import { Slot } from "radix-ui"

// our own look: the variants and sizes of this site, made of the tokens in global.css
const buttonVariants = cva(
  "inline-flex shrink-0 cursor-pointer items-center justify-center whitespace-nowrap transition-colors duration-150 disabled:pointer-events-none disabled:opacity-45 [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4",
  {
    variants: {
      // links take these classes as they are, so nothing may stand in two of them
      variant: {
        default: "gap-2 rounded-control border border-primary bg-primary text-primary-foreground hover:border-muted-foreground hover:bg-muted-foreground",
        outline: "gap-2 rounded-control border border-input bg-transparent text-foreground hover:border-foreground",
        // one of several choices above a list
        chip: "rounded-control border border-border bg-transparent text-foreground hover:border-foreground aria-pressed:border-primary aria-pressed:bg-primary aria-pressed:text-primary-foreground",
        // only words, as in the menu bar
        text: "gap-1 rounded-none border-0 bg-transparent text-foreground underline-offset-4 hover:underline",
      },
      size: {
        default: "min-h-11 px-[23px] py-[9px] text-(length:--label-size)/[24px] font-semibold",
        chip: "min-h-11 px-4 text-[14px]/[20px]",
        label: "min-h-11 p-0 text-(length:--label-size)/[24px] font-semibold",
        caption: "min-h-11 p-0 text-[14px]/[20px]",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  }
)

function Button({
  className,
  variant = "default",
  size = "default",
  asChild = false,
  ...props
}: React.ComponentProps<"button"> &
  VariantProps<typeof buttonVariants> & {
    asChild?: boolean
  }) {
  const Comp = asChild ? Slot.Root : "button"

  return (
    <Comp
      data-slot="button"
      data-variant={variant}
      data-size={size}
      className={cn(buttonVariants({ variant, size, className }))}
      {...props}
    />
  )
}

export { Button, buttonVariants }
