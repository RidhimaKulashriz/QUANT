// Self-checking testbench for top_of_book. Label: SYNTHETIC.
// Directed cases with expected values worked out by hand. Any mismatch is counted, printed as FAIL,
// and the run ends with a non-zero status. A clean run prints "TB PASS".
`timescale 1ns/1ps
module tb_top_of_book;
    reg clk = 0;
    reg rst = 1;
    reg valid = 0;
    reg side = 0;
    reg cancel = 0;
    reg [7:0] price = 0;
    reg [15:0] qty = 0;
    wire bid_valid;
    wire ask_valid;
    wire err;
    wire [7:0] bid_px;
    wire [7:0] ask_px;
    wire [15:0] bid_qty;
    wire [15:0] ask_qty;
    integer errors = 0;
    integer checks = 0;

    top_of_book dut (
        .clk(clk), .rst(rst), .valid(valid), .side(side), .cancel(cancel),
        .price(price), .qty(qty),
        .bid_valid(bid_valid), .bid_px(bid_px), .bid_qty(bid_qty),
        .ask_valid(ask_valid), .ask_px(ask_px), .ask_qty(ask_qty), .err(err)
    );

    always #5 clk = ~clk;

    // Drive one event for one clock, then check the registered outputs.
    task event_ev;
        input s;
        input c;
        input [7:0] p;
        input [15:0] q;
        begin
            @(negedge clk);
            valid = 1; side = s; cancel = c; price = p; qty = q;
            @(negedge clk);
            valid = 0;
        end
    endtask

    task check_top;
        input eb_v;
        input [7:0] eb_p;
        input [15:0] eb_q;
        input ea_v;
        input [7:0] ea_p;
        input [15:0] ea_q;
        input e_err;
        input [8*40-1:0] label;
        begin
            checks = checks + 1;
            if (bid_valid !== eb_v || (eb_v && (bid_px !== eb_p || bid_qty !== eb_q)) ||
                ask_valid !== ea_v || (ea_v && (ask_px !== ea_p || ask_qty !== ea_q)) ||
                err !== e_err) begin
                errors = errors + 1;
                $display("FAIL %0s: bid(%b,%0d,%0d) ask(%b,%0d,%0d) err=%b; expected bid(%b,%0d,%0d) ask(%b,%0d,%0d) err=%b",
                         label, bid_valid, bid_px, bid_qty, ask_valid, ask_px, ask_qty, err,
                         eb_v, eb_p, eb_q, ea_v, ea_p, ea_q, e_err);
            end else begin
                $display("ok   %0s", label);
            end
        end
    endtask

    initial begin
        $dumpfile("tob.vcd");
        $dumpvars(0, tb_top_of_book);
        @(negedge clk);
        @(negedge clk);
        rst = 0;
        check_top(0,0,0, 0,0,0, 0, "after reset");

        event_ev(0, 0, 100, 5);   // add buy 5 @100
        check_top(1,100,5, 0,0,0, 0, "add bid 100x5");

        event_ev(0, 0, 101, 3);   // add buy 3 @101 -> new best bid
        check_top(1,101,3, 0,0,0, 0, "add bid 101x3 (new best)");

        event_ev(0, 0, 101, 2);   // add to the same level
        check_top(1,101,5, 0,0,0, 0, "add bid 101x2 (level grows)");

        event_ev(1, 0, 105, 7);   // add sell 7 @105
        check_top(1,101,5, 1,105,7, 0, "add ask 105x7");

        event_ev(1, 0, 103, 4);   // add sell 4 @103 -> new best ask
        check_top(1,101,5, 1,103,4, 0, "add ask 103x4 (new best)");

        event_ev(0, 1, 101, 5);   // cancel whole bid level 101
        check_top(1,100,5, 1,103,4, 0, "cancel bid 101x5");

        event_ev(0, 1, 100, 6);   // cancel more than resting: rejected
        check_top(1,100,5, 1,103,4, 1, "over-cancel bid 100x6 sets err");

        event_ev(1, 1, 103, 4);   // cancel best ask
        check_top(1,100,5, 1,105,7, 0, "cancel ask 103x4");

        event_ev(1, 1, 105, 7);   // cancel last ask
        check_top(1,100,5, 0,0,0, 0, "cancel ask 105x7 (no asks)");

        event_ev(0, 1, 100, 5);   // cancel last bid
        check_top(0,0,0, 0,0,0, 0, "cancel bid 100x5 (empty)");

        if (errors == 0) begin
            $display("TB PASS: %0d checks", checks);
            $finish;
        end else begin
            $display("TB FAIL: %0d of %0d checks mismatched", errors, checks);
            $fatal(1, "top_of_book testbench failed");
        end
    end
endmodule
