// Placeholder body for a page its owner has not built yet.
export function StubPage({ title, owner }: { title: string; owner: string }) {
  return (
    <section>
      <h1>{title}</h1>
      <p>Stub page, built by Track {owner}.</p>
    </section>
  )
}
