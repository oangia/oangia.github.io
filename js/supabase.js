class SupabaseDatabase {
  constructor(supabaseClient, table) {
    this.client = supabaseClient;
    this.table = table;
  }

  async all() {
    const { data, error } = await this.client
      .from(this.table)
      .select();

    if (error) throw error;
    return data;
  }

  async find(id) {
    const { data, error } = await this.client
      .from(this.table)
      .select()
      .eq('id', id)
      .single();

    if (error) throw error;
    return data;
  }

  async create(values) {
    const { data, error } = await this.client
      .from(this.table)
      .insert(values)
      .select()
      .single();

    if (error) throw error;
    return data;
  }

  async update(id, values) {
    const { data, error } = await this.client
      .from(this.table)
      .update(values)
      .eq('id', id)
      .select()
      .single();

    if (error) throw error;
    return data;
  }

  async delete(id) {
    const { data, error } = await this.client
      .from(this.table)
      .delete()
      .eq('id', id)
      .select()
      .single();

    if (error) throw error;
    return data;
  }
}
