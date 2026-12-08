import SearchIcon from '@mui/icons-material/Search';
import Chip from '@mui/material/Chip';
import InputAdornment from '@mui/material/InputAdornment';
import MenuItem from '@mui/material/MenuItem';
import Stack from '@mui/material/Stack';
import TextField from '@mui/material/TextField';
import type { ReactNode } from 'react';
import type { Filters } from '../../api/posts';
import { useAuthStore } from '../../datastore/authStore';

interface Props {
  filters: Filters;
  onChange: (changes: Filters) => void;
  categories?: string[];
  /** More chips. */
  children?: ReactNode;
}

export function FilterChip({ label, selected, onClick }: { label: string; selected: boolean; onClick: () => void }) {
  return (
    <Chip
      label={label}
      color={selected ? 'primary' : 'default'}
      variant={selected ? 'filled' : 'outlined'}
      aria-pressed={selected}
      onClick={onClick}
    />
  );
}

export default function PostFilters({ filters, onChange, categories, children }: Props) {
  const loggedIn = useAuthStore((state) => state.session !== null);

  return (
    <Stack spacing={1.5}>
      <TextField
        fullWidth
        type="search"
        placeholder="Search"
        value={filters.q}
        onChange={(event) => onChange({ q: event.target.value })}
        slotProps={{
          htmlInput: { 'aria-label': 'Search', maxLength: 100 },
          input: { startAdornment: <InputAdornment position="start"><SearchIcon /></InputAdornment> },
        }}
      />
      <Stack direction="row" useFlexGap sx={{ gap: 1, flexWrap: 'wrap', alignItems: 'center' }}>
        {children}
        {loggedIn && (
          <FilterChip label="Yours" selected={Boolean(filters.mine)} onClick={() => onChange({ mine: filters.mine ? '' : '1' })} />
        )}
        {categories && (
          <TextField
            select
            size="small"
            value={categories.includes(filters.category) ? filters.category : ''}
            onChange={(event) => onChange({ category: event.target.value })}
            slotProps={{ select: { displayEmpty: true, inputProps: { 'aria-label': 'Category' } } }}
            sx={{ ml: 'auto', minWidth: 150 }}
          >
            <MenuItem value="">All categories</MenuItem>
            {categories.map((name) => <MenuItem key={name} value={name}>{name}</MenuItem>)}
          </TextField>
        )}
      </Stack>
    </Stack>
  );
}
