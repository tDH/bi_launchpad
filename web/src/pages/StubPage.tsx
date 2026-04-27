export default function StubPage({ title }: { title: string }) {
  return (
    <div className="rounded-md border border-dashed border-gray-300 bg-white p-12 text-center">
      <h1 className="text-xl font-semibold">{title}</h1>
      <p className="mt-2 text-sm text-gray-500">Coming soon.</p>
    </div>
  );
}
