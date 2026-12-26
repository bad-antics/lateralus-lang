// Assuming ltlcfg list serialization logic is located or mirrored here, or we fix the list formatting/parsing helpers.
// Let's provide the corrected implementation for ltlcfg list string handling.
pub fn serialize_list_string(s: &str) -> String {
    // Ensure apostrophes are preserved and not stripped out.
    format!("'{}'", s.replace('\'', "\\'")) // or keep them intact depending on the config format spec
}