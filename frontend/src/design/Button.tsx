import { Slot } from 'radix-ui';
import type { ButtonHTMLAttributes, ReactNode, Ref } from 'react';
import { cx } from '@/lib/cx';

export type ButtonVariant = 'primary' | 'secondary' | 'quiet';
export type ButtonSize = 'md' | 'sm';

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  iconLeft?: ReactNode;
  iconRight?: ReactNode;
  /** Render the child element (for example a router link) with button styling. */
  asChild?: boolean;
  ref?: Ref<HTMLButtonElement>;
}

/**
 * The one button style set (`.sq-btn` in squad/squad.css): primary is ink, secondary an outline, quiet text only.
 * Disabled is an outline in the strong line with tertiary ink (at least 3:1 in every shipped look), never a fade.
 */
const variants: Record<ButtonVariant, string | null> = { primary: 'sq-btn-primary', secondary: null, quiet: 'sq-btn-quiet' };
const sizes: Record<ButtonSize, string | null> = { md: null, sm: 'sq-btn-sm' };

export function buttonClass(variant: ButtonVariant = 'secondary', size: ButtonSize = 'md', className?: string): string {
  return cx('sq-btn', variants[variant], sizes[size], className);
}

/** One primary button per card or dialog: the one clear next action. Everything else is secondary or quiet. */
export function Button({ variant = 'secondary', size = 'md', iconLeft, iconRight, asChild, className, children, type, ...rest }: ButtonProps) {
  const classes = buttonClass(variant, size, className);
  if (asChild) {
    return (
      <Slot.Root className={classes} {...rest}>
        {children}
      </Slot.Root>
    );
  }
  return (
    <button type={type ?? 'button'} className={classes} {...rest}>
      {iconLeft}
      {children}
      {iconRight}
    </button>
  );
}
