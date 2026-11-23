import { useCallback, useEffect, useId, useMemo, useRef, useState } from "react";
import type { KeyboardEvent, RefObject } from "react";

import type { SuggestPayload } from "~/lib/listing-types";
import { fetchSuggest } from "~/lib/search-api.client";
import { searchStrings } from "./search.strings";

export interface SearchComboboxProps {
  inputId: string;
  inputClassName: string;
  placeholder?: string;
  initialValue?: string;
  inputRef?: RefObject<HTMLInputElement | null>;
  name?: string;
  wrapperClassName?: string;
}

interface Option {
  id: string;
  kind: "book" | "author";
  url: string;
  primary: string;
  secondary: string | null;
}

const EMPTY: SuggestPayload = { query: "", books: [], authors: [] };
const DEBOUNCE_MS = 250;
const MIN_QUERY = 2;

/**
 * The RTL WCAG combobox used by the header and the search page (Story 1.16).
 *
 * The input stays the form control: with JavaScript disabled Enter performs
 * the native GET to `/search`. When hydrated, typing is debounced (~250 ms),
 * every superseded request is aborted, and Arrow/Enter/Escape follow the
 * combobox pattern. Options are activated with aria-activedescendant — focus
 * never leaves the input, so Escape can restore it trivially.
 */
export function SearchCombobox({
  inputId,
  inputClassName,
  placeholder = searchStrings.placeholder,
  initialValue,
  inputRef,
  name = "q",
  wrapperClassName = "relative min-w-0 flex-1",
}: SearchComboboxProps) {
  const listId = useId();
  const localRef = useRef<HTMLInputElement>(null);
  const input = inputRef ?? localRef;
  const [query, setQuery] = useState(initialValue ?? "");
  const [interactive, setInteractive] = useState(false);
  const [results, setResults] = useState<SuggestPayload>(EMPTY);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [failed, setFailed] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);

  // A shared search URL or a client-loader update fills the field without
  // popping a suggestion list before the visitor has typed anything.
  useEffect(() => {
    if (initialValue === undefined) return;
    setQuery((current) => (current === initialValue ? current : initialValue));
    setInteractive(false);
    setOpen(false);
    setActiveIndex(-1);
  }, [initialValue]);

  useEffect(() => {
    const trimmed = query.trim();
    if (!interactive || trimmed.length < MIN_QUERY) {
      setResults(EMPTY);
      setLoading(false);
      setFailed(false);
      setOpen(false);
      setActiveIndex(-1);
      return;
    }

    const controller = new AbortController();
    const timer = setTimeout(() => {
      setLoading(true);
      setFailed(false);
      setOpen(true);
      setActiveIndex(-1);
      fetchSuggest(trimmed, controller.signal)
        .then((payload) => {
          if (controller.signal.aborted) return;
          setResults(payload);
          setLoading(false);
          setOpen(true);
        })
        .catch(() => {
          if (controller.signal.aborted) return;
          setResults(EMPTY);
          setLoading(false);
          setFailed(true);
          setOpen(true);
        });
    }, DEBOUNCE_MS);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [query, interactive]);

  const options = useMemo<Option[]>(
    () => [
      ...results.books.map((book) => ({
        id: `${listId}-book-${book.slug}`,
        kind: "book" as const,
        url: book.url,
        primary: book.titleAr,
        secondary: book.authorLine,
      })),
      ...results.authors.map((author) => ({
        id: `${listId}-author-${author.slug}`,
        kind: "author" as const,
        url: author.url,
        primary: author.nameAr,
        secondary: author.nameFr,
      })),
    ],
    [listId, results],
  );

  const activate = useCallback(
    (index: number) => {
      const option = options[index];
      if (!option) return;
      setOpen(false);
      setInteractive(false);
      // A canonical page is the honest destination: a book opens its book
      // page, an author opens their author page. A bare Enter still submits
      // the surrounding form to /search.
      window.location.assign(option.url);
    },
    [options],
  );

  const onKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    if (event.key === "Escape") {
      if (open) {
        event.preventDefault();
        setOpen(false);
        setActiveIndex(-1);
        input.current?.focus();
      }
      return;
    }
    if (event.key === "ArrowDown") {
      event.preventDefault();
      if (!open) setOpen(true);
      setActiveIndex((current) =>
        options.length === 0 ? -1 : Math.min(options.length - 1, current + 1),
      );
      return;
    }
    if (event.key === "ArrowUp") {
      event.preventDefault();
      if (!open) setOpen(true);
      setActiveIndex((current) =>
        options.length === 0 ? -1 : Math.max(0, current - 1),
      );
      return;
    }
    if (event.key === "Enter" && open && activeIndex >= 0) {
      event.preventDefault();
      activate(activeIndex);
    }
  };

  const activeOption = activeIndex >= 0 ? options[activeIndex] : undefined;

  return (
    <div className={wrapperClassName}>
      <input
        ref={input}
        id={inputId}
        name={name}
        type="search"
        dir="auto"
        role="combobox"
        autoComplete="off"
        spellCheck={false}
        enterKeyHint="search"
        placeholder={placeholder}
        value={query}
        aria-expanded={open}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-haspopup="listbox"
        aria-activedescendant={activeOption?.id}
        onChange={(event) => {
          setInteractive(true);
          setQuery(event.currentTarget.value);
          setOpen(false);
          setActiveIndex(-1);
        }}
        onKeyDown={onKeyDown}
        onBlur={() => setOpen(false)}
        className={inputClassName}
      />

      {open && (
        <ul
          id={listId}
          role="listbox"
          aria-label={searchStrings.suggestionsLabel}
          className="absolute inset-x-0 top-full z-50 mt-1 max-h-80 overflow-y-auto border border-frame bg-paper"
        >
          {loading && (
            <li
              role="presentation"
              className="px-3 py-2 font-sans-ar text-meta text-ink-muted"
            >
              {searchStrings.suggestLoading}
            </li>
          )}
          {!loading && failed && (
            <li
              role="presentation"
              className="px-3 py-2 font-sans-ar text-meta text-ink-muted"
            >
              {searchStrings.suggestError}
            </li>
          )}
          {!loading && !failed && options.length === 0 && (
            <li
              role="presentation"
              className="px-3 py-2 font-sans-ar text-meta text-ink-muted"
            >
              {searchStrings.suggestEmpty}
            </li>
          )}
          {!loading &&
            !failed &&
            options.map((option, index) => (
              <li
                key={option.id}
                id={option.id}
                role="option"
                aria-selected={index === activeIndex}
                onMouseDown={(event) => event.preventDefault()}
                onClick={() => activate(index)}
                className={
                  index === activeIndex
                    ? "cursor-pointer bg-brand-50 px-3 py-2 text-start"
                    : "cursor-pointer px-3 py-2 text-start hover:bg-paper-tint"
                }
              >
                <span className="font-sans-ar text-micro text-ink-faint">
                  {option.kind === "book"
                    ? searchStrings.suggestBookType
                    : searchStrings.suggestAuthorType}
                </span>
                <span className="block font-naskh text-body font-semibold text-ink">
                  {option.primary}
                </span>
                {option.secondary && (
                  <span className="block font-sans-ar text-micro text-ink-muted">
                    {option.secondary}
                  </span>
                )}
              </li>
            ))}
        </ul>
      )}
    </div>
  );
}
