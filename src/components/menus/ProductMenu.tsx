// The product in the breadcrumb: a list of all products
import { ChevronDown } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu';

interface Props {
  name: string;
  products: { name: string; to: string }[];
}
export default function ProductMenu({ name, products }: Props) {
  return (
    <DropdownMenu modal={false}>
      <DropdownMenuTrigger asChild>
        <Button variant="text" size="label" aria-label={`${name}, choose another product`}>
          {name}
          <ChevronDown aria-hidden="true" />
        </Button>
      </DropdownMenuTrigger>
      {/* the names stand right below the name in the breadcrumb */}
      <DropdownMenuContent align="start" alignOffset={-25}>
        {products.map((product) => (
          <DropdownMenuItem key={product.to} asChild>
            <a href={product.to} aria-current={product.name === name ? 'true' : undefined}>
              {product.name}
            </a>
          </DropdownMenuItem>
        ))}
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
