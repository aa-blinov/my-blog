import { buildSearchShards } from '../../utils/search-shards';

export async function getStaticPaths() {
  const { shardKeys } = await buildSearchShards();
  return shardKeys.map((shard) => ({ params: { shard } }));
}

export async function GET({ params }: { params: { shard: string } }) {
  const { shards } = await buildSearchShards();
  const payload = shards[params.shard];
  if (!payload) return new Response('Not found', { status: 404 });
  return Response.json(payload);
}
