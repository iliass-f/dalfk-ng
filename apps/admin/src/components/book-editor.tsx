import { useMemo, useState } from "react";
import { Controller, useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router";
import {
  Button,
  ComboBox,
  FieldError,
  Group,
  Input,
  Label,
  ListBox,
  ListBoxItem,
  NumberField,
  Popover,
  Radio,
  RadioGroup,
  TextArea,
  TextField,
} from "react-aria-components";

import { cx } from "@dalfk/ui";

import { ApiError, apiFetch } from "../lib/api";
import { MediaIngestPanel } from "./media-ingest-panel";
import type {
  AdminBookDetail,
  AdminOptions,
  StockStateKey,
} from "../lib/admin-types";
import {
  buildUpdatePayload,
  SERVER_FIELD_TO_FORM,
  toFormValues,
} from "../lib/editor-form";
import type { EditorValues } from "../lib/editor-form";
import { adminStrings, editorStrings } from "../strings";

const inputClass =
  "min-h-14 w-full border border-frame bg-paper px-3 font-sans-ar text-body text-ink placeholder:text-ink-faint focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus data-[invalid]:border-stock-out";
const labelClass = "font-sans-ar text-label font-semibold text-ink";
const errorClass = "font-sans-ar text-meta text-stock-out";
const hintClass = "font-sans-ar text-meta text-ink-muted";
const legendClass = "px-2 font-naskh text-h3 font-bold text-brand-900";
const radioClass = ({ isSelected }: { isSelected: boolean }) =>
  cx(
    "flex min-h-14 cursor-pointer items-center gap-2 border px-3 font-sans-ar text-label font-semibold",
    isSelected
      ? "border-brand-700 bg-brand-50 text-brand-900"
      : "border-frame text-ink hover:border-brand-500",
  );

const STOCK_LABELS: Record<StockStateKey, string> = {
  available: adminStrings.stockAvailable,
  on_order: adminStrings.stockOnOrder,
  out_of_print: adminStrings.stockOutOfPrint,
  unknown: adminStrings.stockUnknown,
};

function TextControl({
  label,
  value,
  onChange,
  dir = "rtl",
  multiline = false,
  type,
  hint,
  invalid,
  error,
  maxLength,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  dir?: "rtl" | "ltr";
  multiline?: boolean;
  type?: string;
  hint?: string;
  invalid?: boolean;
  error?: string;
  maxLength?: number;
}) {
  return (
    <TextField
      value={value}
      onChange={onChange}
      isInvalid={invalid}
      className="flex flex-col gap-1"
    >
      <Label className={labelClass}>{label}</Label>
      {multiline ? (
        <TextArea
          dir={dir}
          rows={6}
          maxLength={maxLength}
          className={cx(inputClass, "py-2 leading-relaxed")}
        />
      ) : (
        <Input
          dir={dir}
          type={type}
          maxLength={maxLength}
          className={cx(
            inputClass,
            dir === "ltr" && "font-sans-latin text-start",
          )}
        />
      )}
      {hint && <p className={hintClass}>{hint}</p>}
      <FieldError className={errorClass}>{error}</FieldError>
    </TextField>
  );
}

function NumberControl({
  label,
  value,
  onChange,
  min = 0,
  step,
  formatOptions,
  invalid,
  error,
  dir = "rtl",
}: {
  label: string;
  value: number | undefined;
  onChange: (value: number | undefined) => void;
  min?: number;
  step?: number;
  formatOptions?: Intl.NumberFormatOptions;
  invalid?: boolean;
  error?: string;
  dir?: "rtl" | "ltr";
}) {
  return (
    <NumberField
      value={value ?? Number.NaN}
      onChange={(next) =>
        onChange(Number.isNaN(next) ? undefined : next)
      }
      minValue={min}
      step={step}
      formatOptions={formatOptions}
      isInvalid={invalid}
      className="flex flex-col gap-1"
    >
      <Label className={labelClass}>{label}</Label>
      <Group className="flex min-h-14 items-stretch border border-frame bg-paper focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-focus">
        <Button
          slot="decrement"
          className="inline-flex min-w-14 items-center justify-center border-e border-frame text-body text-ink hover:bg-paper-tint"
        >
          −
        </Button>
        <Input
          dir={dir}
          className="min-w-0 flex-1 bg-transparent px-3 text-center font-sans-latin text-body text-ink"
        />
        <Button
          slot="increment"
          className="inline-flex min-w-14 items-center justify-center border-s border-frame text-body text-ink hover:bg-paper-tint"
        >
          +
        </Button>
      </Group>
      <FieldError className={errorClass}>{error}</FieldError>
    </NumberField>
  );
}

function OptionRadio({
  value,
  label,
  isDisabled,
}: {
  value: string;
  label: string;
  isDisabled?: boolean;
}) {
  return (
    <Radio value={value} isDisabled={isDisabled} className={radioClass}>
      {label}
    </Radio>
  );
}

function CategoryPicker({
  value,
  onChange,
  options,
  invalid,
  error,
}: {
  value: number | null;
  onChange: (value: number | null) => void;
  options: AdminOptions["categories"];
  invalid?: boolean;
  error?: string;
}) {
  return (
    <div className="flex flex-col gap-1">
      <ComboBox
        selectedKey={value}
        onSelectionChange={(key) =>
          onChange(key === null ? null : Number(key))
        }
        items={options}
        isInvalid={invalid}
        className="flex flex-col gap-1"
      >
        <Label className={labelClass}>{adminStrings.category}</Label>
        <div className="flex items-stretch">
          <Input className={inputClass} />
          <Button className="inline-flex min-h-14 min-w-14 items-center justify-center border border-s-0 border-frame bg-paper text-ink hover:bg-paper-tint">
            ▾
          </Button>
        </div>
        <Popover className="max-h-64 w-[var(--trigger-width)] overflow-auto border border-frame bg-paper shadow-none">
          <ListBox items={options} className="outline-none">
            {(item) => (
              <ListBoxItem
                id={item.id}
                textValue={`${item.nameAr} ${item.nameFr ?? ""}`}
                className="flex min-h-14 cursor-pointer items-center gap-2 px-3 font-sans-ar outline-none data-[focused]:bg-brand-50 data-[focused]:text-brand-900"
              >
                {item.nameAr}
                {item.nameFr && (
                  <span dir="ltr" className="font-sans-latin text-meta text-ink-muted">
                    {item.nameFr}
                  </span>
                )}
              </ListBoxItem>
            )}
          </ListBox>
        </Popover>
        <FieldError className={errorClass}>{error}</FieldError>
      </ComboBox>
      {value !== null && (
        <button
          type="button"
          onClick={() => onChange(null)}
          className="inline-flex min-h-14 items-center self-start font-sans-ar text-label text-brand-700 underline underline-offset-2"
        >
          {editorStrings.clearCategory}
        </button>
      )}
    </div>
  );
}

function AuthorPicker({
  value,
  onChange,
  options,
  invalid,
  error,
}: {
  value: number[];
  onChange: (value: number[]) => void;
  options: AdminOptions["authors"];
  invalid?: boolean;
  error?: string;
}) {
  // Remounting after each pick clears the search box without extra state in
  // the combobox itself; the chosen author appears as a removable chip.
  const [pickerKey, setPickerKey] = useState(0);
  const selected = useMemo(
    () => new Set(value),
    [value],
  );
  const available = options.filter((author) => !selected.has(author.id));
  const byId = useMemo(
    () => new Map(options.map((author) => [author.id, author])),
    [options],
  );

  return (
    <div className="flex flex-col gap-2">
      <p className={labelClass}>{editorStrings.authors}</p>

      {value.length === 0 ? (
        <p className="font-sans-ar text-meta text-ink-muted">
          {editorStrings.noAuthors}
        </p>
      ) : (
        <ul className="flex flex-wrap gap-2">
          {value.map((id) => {
            const author = byId.get(id);
            const name = author?.nameAr ?? String(id);
            return (
              <li
                key={id}
                className="flex items-center gap-1 border border-frame bg-paper-tint"
              >
                <span className="ps-3 font-sans-ar text-label text-ink">
                  {name}
                </span>
                <button
                  type="button"
                  onClick={() => onChange(value.filter((item) => item !== id))}
                  aria-label={`احذف ${name}`}
                  className="inline-flex min-h-14 min-w-14 items-center justify-center text-body text-stock-out hover:bg-brand-50"
                >
                  ×
                </button>
              </li>
            );
          })}
        </ul>
      )}

      <ComboBox
        key={pickerKey}
        selectedKey={null}
        onSelectionChange={(key) => {
          if (key === null) return;
          const id = Number(key);
          if (!selected.has(id)) onChange([...value, id]);
          setPickerKey((current) => current + 1);
        }}
        items={available}
        isInvalid={invalid}
        className="flex flex-col gap-1"
      >
        <Label className="sr-only">{editorStrings.addAuthor}</Label>
        <div className="flex items-stretch">
          <Input
            placeholder={editorStrings.authorSearch}
            className={inputClass}
          />
          <Button className="inline-flex min-h-14 min-w-14 items-center justify-center border border-s-0 border-frame bg-paper text-ink hover:bg-paper-tint">
            ▾
          </Button>
        </div>
        <Popover className="max-h-64 w-[var(--trigger-width)] overflow-auto border border-frame bg-paper">
          <ListBox items={available} className="outline-none">
            {(item) => (
              <ListBoxItem
                id={item.id}
                textValue={`${item.nameAr} ${item.nameFr ?? ""}`}
                className="flex min-h-14 cursor-pointer items-center gap-2 px-3 font-sans-ar outline-none data-[focused]:bg-brand-50 data-[focused]:text-brand-900"
              >
                {item.nameAr}
                {item.nameFr && (
                  <span dir="ltr" className="font-sans-latin text-meta text-ink-muted">
                    {item.nameFr}
                  </span>
                )}
              </ListBoxItem>
            )}
          </ListBox>
        </Popover>
      </ComboBox>
      {error && (
        <p role="alert" className={errorClass}>
          {error}
        </p>
      )}
    </div>
  );
}

export interface BookEditorProps {
  book: AdminBookDetail;
  options: AdminOptions;
}

/**
 * The Arabic-first editor (Story 2.3). react-hook-form owns field state and
 * server field errors; React Aria owns keyboard/ARIA behavior for every
 * control. Arabic fields take focus in RTL, French/Latin fields carry their
 * own `dir="ltr"` so a mixed-script value never truncates mid-word.
 */
export function BookEditor({ book, options }: BookEditorProps) {
  const navigate = useNavigate();
  // The latest server truth for this book. Save/publish/clone responses are
  // authoritative, so the editor never needs a full loader round trip (and
  // never copies catalog state into a store).
  const [current, setCurrent] = useState(book);
  const [status, setStatus] = useState<
    "saved" | "published" | "unpublished" | "cloned" | null
  >(null);
  const [serverError, setServerError] = useState<string | null>(null);
  const [publicationBusy, setPublicationBusy] = useState<
    "publish" | "unpublish" | "clone" | null
  >(null);

  const {
    control,
    handleSubmit,
    reset,
    watch,
    setError,
    clearErrors,
    formState: { errors, isSubmitting, isDirty },
  } = useForm<EditorValues>({
    defaultValues: toFormValues(book),
    mode: "onBlur",
    reValidateMode: "onChange",
  });

  const attributionKind = watch("attributionKind");
  const stockState = watch("stockState");
  const edition = current.edition;
  const published = edition?.isPublished ?? false;

  function applyApiError(error: unknown) {
    if (!(error instanceof ApiError)) {
      setServerError(editorStrings.saveFailed);
      return;
    }
    if (error.status === 401) {
      navigate("/login");
      return;
    }
    let marked = false;
    for (const [serverField, message] of Object.entries(error.fields)) {
      const field = SERVER_FIELD_TO_FORM[serverField];
      if (field) {
        setError(field, { type: "server", message });
        marked = true;
      }
    }
    // Errors that belong to a field render beneath it; everything else is a
    // plain Arabic banner. No machine code or stack trace ever appears.
    setServerError(marked ? null : error.message);
  }

  const onSubmit = handleSubmit(async (values) => {
    setStatus(null);
    setServerError(null);
    clearErrors();
    try {
      const updated = await apiFetch<AdminBookDetail>(
        `/api/admin/books/${current.id}`,
        {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(buildUpdatePayload(values, edition)),
        },
      );
      setCurrent(updated);
      reset(toFormValues(updated));
      setStatus("saved");
    } catch (error) {
      applyApiError(error);
    }
  });

  async function changePublication(action: "publish" | "unpublish") {
    if (!edition) return;
    setStatus(null);
    setServerError(null);
    clearErrors();
    setPublicationBusy(action);
    try {
      const updated = await apiFetch<AdminBookDetail>(
        `/api/admin/editions/${edition.id}/${action}`,
        { method: "POST" },
      );
      setCurrent(updated);
      setStatus(action === "publish" ? "published" : "unpublished");
    } catch (error) {
      applyApiError(error);
    } finally {
      setPublicationBusy(null);
    }
  }

  async function createClone() {
    if (!edition) return;
    setStatus(null);
    setServerError(null);
    clearErrors();
    setPublicationBusy("clone");
    try {
      const updated = await apiFetch<AdminBookDetail>(
        `/api/admin/editions/${edition.id}/clone`,
        { method: "POST" },
      );
      setCurrent(updated);
      reset(toFormValues(updated));
      setStatus("cloned");
    } catch (error) {
      applyApiError(error);
    } finally {
      setPublicationBusy(null);
    }
  }

  const publishBlocked = published === false && stockState === "unknown";
  const saveDisabled = isSubmitting || publicationBusy !== null;
  const publishDisabled =
    publishBlocked || isDirty || publicationBusy !== null || isSubmitting;

  return (
    <section className="mx-auto max-w-4xl">
      <Link
        to="/books"
        className="inline-flex min-h-14 items-center font-sans-ar text-label text-brand-700 underline underline-offset-2"
      >
        {editorStrings.backToList}
      </Link>

      <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
        <h1 className="font-naskh text-h1 font-bold text-brand-900">
          {current.titleAr}
        </h1>
        {edition && (
          <span
            className={cx(
              "inline-flex min-h-8 items-center border px-2 font-sans-ar text-label font-semibold",
              published
                ? "border-brand-700 bg-brand-50 text-brand-900"
                : "border-ink-faint text-ink-muted",
            )}
          >
            {published ? editorStrings.statusPublished : editorStrings.statusDraft}
          </span>
        )}
      </div>

      <form onSubmit={onSubmit} noValidate className="mt-6 flex flex-col gap-8">
        <fieldset className="border border-frame px-4 py-5 md:px-6">
          <legend className={legendClass}>{editorStrings.bookSection}</legend>
          <div className="grid gap-4 md:grid-cols-2">
            <Controller
              control={control}
              name="titleAr"
              rules={{
                validate: (value) =>
                  value.trim() !== "" || editorStrings.titleRequired,
              }}
              render={({ field, fieldState }) => (
                <TextControl
                  label={editorStrings.titleAr}
                  value={field.value}
                  onChange={field.onChange}
                  invalid={fieldState.invalid}
                  error={fieldState.error?.message}
                />
              )}
            />

            <Controller
              control={control}
              name="titleFr"
              rules={{
                maxLength: {
                  value: 300,
                  message: editorStrings.titleFrLong,
                },
              }}
              render={({ field, fieldState }) => (
                <TextControl
                  label={editorStrings.titleFr}
                  value={field.value}
                  onChange={field.onChange}
                  dir="ltr"
                  invalid={fieldState.invalid}
                  error={fieldState.error?.message}
                />
              )}
            />

            <Controller
              control={control}
              name="categoryId"
              render={({ field, fieldState }) => (
                <CategoryPicker
                  value={field.value}
                  onChange={field.onChange}
                  options={options.categories}
                  invalid={fieldState.invalid}
                  error={fieldState.error?.message}
                />
              )}
            />

            <div className="md:row-span-2">
              <Controller
                control={control}
                name="authorIds"
                render={({ field }) => (
                  <AuthorPicker
                    value={field.value}
                    onChange={field.onChange}
                    options={options.authors}
                    invalid={Boolean(errors.authorIds)}
                    error={errors.authorIds?.message}
                  />
                )}
              />
            </div>

            <div className="md:col-span-2">
              <Controller
                control={control}
                name="description"
                render={({ field, fieldState }) => (
                  <TextControl
                    label={editorStrings.description}
                    value={field.value}
                    onChange={field.onChange}
                    multiline
                    hint={editorStrings.descriptionHint}
                    invalid={fieldState.invalid}
                    error={fieldState.error?.message}
                  />
                )}
              />
            </div>

            <Controller
              control={control}
              name="attributionKind"
              render={({ field }) => (
                <RadioGroup
                  value={field.value}
                  onChange={field.onChange}
                  className="flex flex-col gap-1"
                >
                  <Label className={labelClass}>
                    {editorStrings.attributionKind}
                  </Label>
                  <div className="grid gap-2 sm:grid-cols-3 md:col-span-2">
                    <OptionRadio
                      value="published_by"
                      label={editorStrings.attributionPublishedBy}
                    />
                    <OptionRadio
                      value="distributed_for"
                      label={editorStrings.attributionDistributedFor}
                    />
                    <OptionRadio
                      value="co_published"
                      label={editorStrings.attributionCoPublished}
                    />
                  </div>
                </RadioGroup>
              )}
            />

            {attributionKind !== "published_by" && (
              <Controller
                control={control}
                name="attributionName"
                rules={{
                  validate: (value) =>
                    value.trim() !== "" ||
                    editorStrings.attributionNameRequired,
                }}
                render={({ field, fieldState }) => (
                  <TextControl
                    label={editorStrings.attributionName}
                    value={field.value}
                    onChange={field.onChange}
                    invalid={fieldState.invalid}
                    error={fieldState.error?.message}
                  />
                )}
              />
            )}

            <Controller
              control={control}
              name="legalRole"
              render={({ field }) => (
                <RadioGroup
                  value={field.value}
                  onChange={field.onChange}
                  className="flex flex-col gap-1 md:col-span-2"
                >
                  <Label className={labelClass}>
                    {editorStrings.legalRole}
                  </Label>
                  <div className="grid gap-2 sm:grid-cols-3">
                    <OptionRadio
                      value="code"
                      label={editorStrings.legalRoleCode}
                    />
                    <OptionRadio
                      value="commentary"
                      label={editorStrings.legalRoleCommentary}
                    />
                    <OptionRadio
                      value="doctrine"
                      label={editorStrings.legalRoleDoctrine}
                    />
                  </div>
                </RadioGroup>
              )}
            />
          </div>
        </fieldset>

        <fieldset className="border border-frame px-4 py-5 md:px-6">
          <legend className={legendClass}>{editorStrings.editionSection}</legend>
          {edition ? (
            <div className="grid gap-4 md:grid-cols-2">
              <Controller
                control={control}
                name="editionNumber"
                rules={{
                  validate: (value) =>
                    (typeof value === "number" && value >= 1) ||
                    editorStrings.editionNumberMin,
                }}
                render={({ field, fieldState }) => (
                  <NumberControl
                    label={editorStrings.editionNumber}
                    value={field.value}
                    onChange={field.onChange}
                    min={1}
                    invalid={fieldState.invalid}
                    error={fieldState.error?.message}
                  />
                )}
              />

              <Controller
                control={control}
                name="priceMad"
                rules={{
                  validate: (value) =>
                    (typeof value === "number" && value >= 0) ||
                    editorStrings.priceRequired,
                }}
                render={({ field, fieldState }) => (
                  <NumberControl
                    label={editorStrings.priceMad}
                    value={field.value}
                    onChange={field.onChange}
                    min={0}
                    step={0.01}
                    formatOptions={{
                      minimumFractionDigits: 2,
                      maximumFractionDigits: 2,
                    }}
                    invalid={fieldState.invalid}
                    error={fieldState.error?.message}
                  />
                )}
              />

              <Controller
                control={control}
                name="printDate"
                render={({ field, fieldState }) => (
                  <TextControl
                    label={editorStrings.printDate}
                    value={field.value}
                    onChange={field.onChange}
                    type="date"
                    dir="ltr"
                    invalid={fieldState.invalid}
                    error={fieldState.error?.message}
                  />
                )}
              />

              <Controller
                control={control}
                name="stockState"
                rules={{
                  validate: (value) =>
                    (value !== "unknown" || !published) ||
                    editorStrings.publishedStockHint,
                }}
                render={({ field, fieldState }) => (
                  <RadioGroup
                    value={field.value}
                    onChange={field.onChange}
                    isInvalid={fieldState.invalid}
                    className="flex flex-col gap-1"
                  >
                    <Label className={labelClass}>
                      {editorStrings.stockState}
                    </Label>
                    <div className="grid gap-2 sm:grid-cols-2">
                      {(
                        [
                          "available",
                          "on_order",
                          "out_of_print",
                          "unknown",
                        ] as const
                      ).map((state) => (
                        <OptionRadio
                          key={state}
                          value={state}
                          label={STOCK_LABELS[state]}
                          isDisabled={published && state === "unknown"}
                        />
                      ))}
                    </div>
                    {published && (
                      <p className={hintClass}>
                        {editorStrings.publishedStockHint}
                      </p>
                    )}
                    <FieldError className={errorClass}>
                      {fieldState.error?.message}
                    </FieldError>
                  </RadioGroup>
                )}
              />

              <Controller
                control={control}
                name="pageCount"
                rules={{
                  validate: (value) =>
                    value === undefined ||
                    value > 0 ||
                    editorStrings.pageCountMin,
                }}
                render={({ field, fieldState }) => (
                  <NumberControl
                    label={editorStrings.pageCount}
                    value={field.value}
                    onChange={field.onChange}
                    min={1}
                    invalid={fieldState.invalid}
                    error={fieldState.error?.message}
                  />
                )}
              />

              <Controller
                control={control}
                name="isbn"
                rules={{
                  maxLength: {
                    value: 20,
                    message: editorStrings.isbnLong,
                  },
                }}
                render={({ field, fieldState }) => (
                  <TextControl
                    label={editorStrings.isbn}
                    value={field.value}
                    onChange={field.onChange}
                    dir="ltr"
                    maxLength={20}
                    invalid={fieldState.invalid}
                    error={fieldState.error?.message}
                  />
                )}
              />

              <Controller
                control={control}
                name="widthMm"
                rules={{
                  validate: (value) =>
                    value === undefined ||
                    value > 0 ||
                    editorStrings.dimensionMin,
                }}
                render={({ field, fieldState }) => (
                  <NumberControl
                    label={editorStrings.widthMm}
                    value={field.value}
                    onChange={field.onChange}
                    min={1}
                    invalid={fieldState.invalid}
                    error={fieldState.error?.message}
                  />
                )}
              />

              <Controller
                control={control}
                name="heightMm"
                rules={{
                  validate: (value) =>
                    value === undefined ||
                    value > 0 ||
                    editorStrings.dimensionMin,
                }}
                render={({ field, fieldState }) => (
                  <NumberControl
                    label={editorStrings.heightMm}
                    value={field.value}
                    onChange={field.onChange}
                    min={1}
                    invalid={fieldState.invalid}
                    error={fieldState.error?.message}
                  />
                )}
              />
            </div>
          ) : (
            <p className="font-sans-ar text-body text-ink-muted">
              {editorStrings.noEdition}
            </p>
          )}
        </fieldset>

        {serverError && (
          <p
            role="alert"
            className="border border-stock-out p-4 font-sans-ar text-body text-stock-out"
          >
            {serverError}
          </p>
        )}

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="submit"
            aria-busy={isSubmitting}
            disabled={saveDisabled}
            className="inline-flex min-h-14 items-center border border-brand-700 bg-brand-700 px-6 font-sans-ar text-body font-semibold text-paper hover:bg-brand-900 disabled:opacity-60"
          >
            {isSubmitting ? editorStrings.saving : editorStrings.save}
          </button>
          <Link
            to="/books"
            className="inline-flex min-h-14 items-center border border-frame px-5 font-sans-ar text-body font-semibold text-brand-700 hover:border-brand-500"
          >
            {editorStrings.backToList}
          </Link>
          {status && (
            <p
              role="status"
              aria-live="polite"
              className="font-sans-ar text-meta text-stock-available"
            >
              {status === "saved"
                ? editorStrings.saved
                : status === "published"
                  ? editorStrings.published
                  : status === "cloned"
                    ? editorStrings.cloned
                    : editorStrings.unpublished}
            </p>
          )}
        </div>
      </form>

      {edition && <MediaIngestPanel key={edition.id} editionId={edition.id} />}

      {edition && (
        <section className="mt-8 border border-frame bg-paper-tint p-4 md:p-6">
          <h2 className="font-naskh text-h3 font-bold text-brand-900">
            {editorStrings.publicationSection}
          </h2>
          <p className="mt-2 font-sans-ar text-body text-ink">
            {published
              ? editorStrings.statusPublished
              : editorStrings.statusDraft}
          </p>
          {published && (
            <p className={cx(hintClass, "mt-1")}>{editorStrings.cloneHint}</p>
          )}

          <div className="mt-4 flex flex-wrap items-center gap-3">
            {published ? (
              <>
                <button
                  type="button"
                  onClick={createClone}
                  disabled={publicationBusy !== null || isSubmitting}
                  aria-busy={publicationBusy === "clone"}
                  className="inline-flex min-h-14 items-center border border-brand-700 bg-paper px-5 font-sans-ar text-body font-semibold text-brand-700 hover:bg-brand-50 disabled:opacity-60"
                >
                  {publicationBusy === "clone"
                    ? editorStrings.cloning
                    : editorStrings.clone}
                </button>
                <button
                  type="button"
                  onClick={() => changePublication("unpublish")}
                  disabled={publicationBusy !== null || isSubmitting}
                  aria-busy={publicationBusy === "unpublish"}
                  className="inline-flex min-h-14 items-center border border-stock-out px-5 font-sans-ar text-body font-semibold text-stock-out hover:bg-paper disabled:opacity-60"
                >
                  {publicationBusy === "unpublish"
                    ? editorStrings.unpublishing
                    : editorStrings.unpublish}
                </button>
              </>
            ) : (
              <button
                type="button"
                onClick={() => changePublication("publish")}
                disabled={publishDisabled}
                aria-busy={publicationBusy === "publish"}
                className="inline-flex min-h-14 items-center border border-brand-700 bg-brand-700 px-5 font-sans-ar text-body font-semibold text-paper hover:bg-brand-900 disabled:opacity-60"
              >
                {publicationBusy === "publish"
                  ? editorStrings.publishing
                  : editorStrings.publish}
              </button>
            )}
            <p className={hintClass}>
              {publishBlocked
                ? editorStrings.publishBlocked
                : isDirty
                  ? editorStrings.saveFirst
                  : editorStrings.rebuildNote}
            </p>
          </div>
        </section>
      )}
    </section>
  );
}
