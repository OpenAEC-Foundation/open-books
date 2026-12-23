fn main() {
    for name in std::env::args().skip(1) {
        let data=std::fs::read(&name).unwrap();
        let file=ifccad::load_ifccad_bytes(&data, Default::default()).unwrap();
        println!("{} {}",name,file.document().model.entities.len());
    }
}
