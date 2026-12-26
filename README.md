# avro

Reads and writes [Apache Avro](https://avro.apache.org), the format with schemas that Kafka, Hadoop and many data
stores use.

- `Parse` reads a schema. `Canonical` and `Fingerprint` give its standard form and the number that stands for it.
- `NewDecoder` reads values. `Field`, `Item`, `Each` and `Kind` walk them, `AsInteger`, `AsText`, `AsDecimal` and so on
  return what they hold, and `JSON` shows them.
- `NewDecoderAs` reads what was written with an older or a newer schema: with new names, wider numbers, and fields that
  came or went. `Gap` tells whether one schema can read all that another one writes.
- `NewEncoder` writes values step by step, with the fields of a record in any order. `FromJSON` writes a whole value
  from JSON.
- `Open` and `NewFile` read and write files of values, plain or with Deflate, Snappy or Zstandard.
- `Label` and `Unlabel` put the number of a schema registry before a message, as Kafka programs do, and `Seal` and
  `Unseal` do so with a fingerprint.

A decoder keeps one value at a time and uses its memory again, so reading many is cheap. Values that nest more than 200
deep are errors. A file that is read has to fit in memory, while one that is written can be taken piece by piece. Dates
and times come as the whole numbers that they are, and `Meaning` tells which kind. Files with bzip2 or xz are not
read, and the package does not talk to a schema registry itself.

## Use

```
dependency avro ^0.1.0 registry foundation
```

```foundation
import avro
import octets

fn schema() Result<avro.Schema, String> {
    avro.Parse(
        "{\"type\":\"record\",\"name\":\"Person\",\"fields\":[" +
        "{\"name\":\"name\",\"type\":\"string\"}," +
        "{\"name\":\"age\",\"type\":[\"null\",\"int\"],\"default\":null}]}"
    )
}

fn write(schema avro.Schema) Result<octets.Octets, String> {
    var to = avro.NewEncoder(schema)
    to.StartMap()
    to.Key("name")
    to.Text("Ada")
    to.Key("age")
    to.Integer(36)
    to.End()
    to.Finish()
}

fn nameOf(schema avro.Schema, data octets.Octets) Option<String> {
    var decoder = avro.NewDecoder(schema)
    const person = decoder.Read(data) else {
        return .None
    }
    const name = decoder.Values.Field(person, "name") else {
        return .None
    }
    decoder.Values.AsText(name)
}
```

The tests read values with random schemas that [fastavro](https://github.com/fastavro/fastavro) wrote, which
`gen/main.py` makes. Thousands more, pairs of schemas and files in both directions were compared with it as well.

## License

MIT OR Apache-2.0.
