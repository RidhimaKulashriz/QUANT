// Top-of-book tracker. Label: SYNTHETIC test design.
// Keeps the resting quantity at each of 256 price ticks, for bids and asks, and reports the best
// bid (highest price with quantity) and best ask (lowest price with quantity).
// Events: valid + side + cancel + price + qty. Adds increase the level. Cancels decrease it;
// cancelling more than the level holds sets err for one cycle and changes nothing.
// Outputs are registered and reflect the state after the most recent clock edge.
module top_of_book (
    input  wire        clk,
    input  wire        rst,
    input  wire        valid,
    input  wire        side,      // 0 = buy (bid), 1 = sell (ask)
    input  wire        cancel,    // 0 = add, 1 = cancel
    input  wire [7:0]  price,
    input  wire [15:0] qty,
    output reg         bid_valid,
    output reg  [7:0]  bid_px,
    output reg  [15:0] bid_qty,
    output reg         ask_valid,
    output reg  [7:0]  ask_px,
    output reg  [15:0] ask_qty,
    output reg         err
);
    reg [31:0] bq [0:255];
    reg [31:0] aq [0:255];
    integer i;
    reg [31:0] cur;

    always @(posedge clk) begin
        if (rst) begin
            for (i = 0; i < 256; i = i + 1) begin
                bq[i] = 0;
                aq[i] = 0;
            end
            bid_valid <= 0; bid_px <= 0; bid_qty <= 0;
            ask_valid <= 0; ask_px <= 0; ask_qty <= 0;
            err <= 0;
        end else begin
            err <= 0;
            if (valid) begin
                if (!cancel) begin
                    if (side == 1'b0) bq[price] = bq[price] + qty;
                    else              aq[price] = aq[price] + qty;
                end else begin
                    cur = (side == 1'b0) ? bq[price] : aq[price];
                    if (cur < qty) begin
                        err <= 1'b1;
                    end else begin
                        if (side == 1'b0) bq[price] = bq[price] - qty;
                        else              aq[price] = aq[price] - qty;
                    end
                end
            end
            // best bid: highest tick with quantity
            bid_valid <= 0; bid_px <= 0; bid_qty <= 0;
            for (i = 0; i < 256; i = i + 1) begin
                if (bq[i] != 0) begin
                    bid_valid <= 1; bid_px <= i; bid_qty <= bq[i];
                end
            end
            // best ask: lowest tick with quantity (scan high to low so the lowest wins)
            ask_valid <= 0; ask_px <= 0; ask_qty <= 0;
            for (i = 255; i >= 0; i = i - 1) begin
                if (aq[i] != 0) begin
                    ask_valid <= 1; ask_px <= i; ask_qty <= aq[i];
                end
            end
        end
    end
endmodule
