from feast import Entity

building_entity = Entity(
    name="building_id",
    join_keys=["building_id"],
    description="Campus building identifier",
)

room_entity = Entity(
    name="room_id",
    join_keys=["room_id"],
    description="Room within a building",
)

device_entity = Entity(
    name="device_id",
    join_keys=["device_id"],
    description="IoT sensor device",
)
